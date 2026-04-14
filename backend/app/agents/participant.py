from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.core.state import RoundtableState
from app.core.llm_factory import create_chat_model
from app.core.crypto import decrypt_api_key
from app.core.db import SessionLocal, MeetingAgent, LLMProfile
from app.core.runtime import record_message, get_transcript

def participant_speak(state: RoundtableState):
    """节点3：被点名的 AI 参会者发言"""
    meeting_id = state.get("meeting_id")
    if not meeting_id:
        raise RuntimeError("missing meeting_id")
    speaker_name = state["next_speaker"]
    speaker = next((p for p in state["participants"] if p.name == speaker_name), None)
    speaker_role = speaker.role_description if speaker else "参会者"

    with SessionLocal() as db:
        agent = (
            db.query(MeetingAgent)
            .filter(MeetingAgent.meeting_id == meeting_id, MeetingAgent.name == speaker_name)
            .first()
        )
        if not agent or not agent.llm_profile_id:
            raise RuntimeError("meeting_agent 未就绪")
        profile = db.query(LLMProfile).filter(LLMProfile.id == agent.llm_profile_id).first()
        if not profile:
            raise RuntimeError("llm_profile 不存在")

    llm = None
    if (profile.provider or "").lower() != "mock":
        api_key = decrypt_api_key(profile.api_key_encrypted)
        llm = create_chat_model(
            model=profile.model,
            temperature=float(agent.temperature),
            api_key=api_key,
            base_url=profile.base_url,
        )
    
    from langchain_core.messages import HumanMessage
    
    # 智谱 API 对 message 的顺序和角色有严格要求，最好把历史记录拼接成一个 HumanMessage
    history_text = get_transcript(meeting_id, limit=80)

    phase = state.get("phase", "statement")
    if phase == "statement":
        human_prompt = "这是之前的讨论记录：\n{history}\n\n当前是第一轮【各自陈述】阶段，请直接给出你的开场陈述（围绕你的核心立场），不要有其他寒暄。"
    else:
        human_prompt = "这是之前的讨论记录：\n{history}\n\n当前是【自由讨论】阶段，请结合之前的讨论记录和主持人提问，给出你的回应或反驳。"
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是圆桌会议的参会者。
你的名字是：{name}
你的身份设定是：{role}
会议议题是：{topic}

语言要符合你的人设，直接给出你的发言，不要有多余的解释。"""),
        ("human", human_prompt)
    ])
    
    if llm is None:
        content = f"（模拟参会者）我的立场：{agent.role_label}。基于目前讨论：{history_text[-120:]}。我认为我们应该围绕议题提出可执行的共识。"
        class _R:
            def __init__(self, c: str):
                self.content = c
        response = _R(content)
    else:
        chain = prompt | llm
        response = chain.invoke({
            "name": speaker_name,
            "role": agent.prompt or speaker_role,
            "topic": state["topic"],
            "history": history_text
        })
    
    print(f"\n🗣️ [{speaker_name}]: {response.content}")
    
    # 存入数据库
    record_message(meeting_id, speaker=speaker_name, role="participant", content=response.content, meeting_agent_id=agent.id)

    return {
        "messages": [AIMessage(content=response.content, name=speaker_name)],
        "next_speaker": ""
    }
