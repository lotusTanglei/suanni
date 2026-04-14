import random
from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import PydanticOutputParser
from app.core.state import RoundtableState, HostDecision
from app.core.llm_factory import create_chat_model
from app.core.crypto import decrypt_api_key
from app.core.db import SessionLocal, MeetingAgent, LLMProfile
from app.core.runtime import record_message, emit_event, get_transcript

def host_facilitate(state: RoundtableState):
    """节点2：主持人控场，决定下一个发言人"""
    meeting_id = state.get("meeting_id")
    if not meeting_id:
        raise RuntimeError("missing meeting_id")

    with SessionLocal() as db:
        host_agent = (
            db.query(MeetingAgent)
            .filter(MeetingAgent.meeting_id == meeting_id, MeetingAgent.kind == "host")
            .first()
        )
        if not host_agent:
            host_agent = (
                db.query(MeetingAgent)
                .filter(MeetingAgent.meeting_id == meeting_id, MeetingAgent.is_host == 1)
                .first()
            )
        if not host_agent or not host_agent.llm_profile_id:
            raise RuntimeError("host agent 未就绪")
        host_profile = db.query(LLMProfile).filter(LLMProfile.id == host_agent.llm_profile_id).first()
        if not host_profile:
            raise RuntimeError("host llm_profile 不存在")

    llm = None
    if (host_profile.provider or "").lower() != "mock":
        api_key = decrypt_api_key(host_profile.api_key_encrypted)
        llm = create_chat_model(
            model=host_profile.model,
            temperature=float(host_agent.temperature),
            api_key=api_key,
            base_url=host_profile.base_url,
        )
    
    participant_names = [p.name for p in state["participants"]]
    human_instruction = "当前有人类(Human)参与，你可以偶尔邀请 'Human' 发言。" if state["human_mode"] == "participant" else "人类目前是旁观者，不要邀请人类发言。"
    
    current_turn = state.get("current_turn", 1)
    max_turns = state.get("max_turns", 10)
    phase = state.get("phase", "statement")
    statement_queue = state.get("statement_queue", [])
    
    parser = PydanticOutputParser(pydantic_object=HostDecision)

    if phase == "statement":
        if statement_queue:
            next_speaker = statement_queue[0]
            system_instruction = f"""当前是第一轮【各自陈述】阶段。
你的任务是：
1. 发表简短的串场词。
2. 明确邀请下一位还未陈述的嘉宾【{next_speaker}】发表他对【{state['topic']}】的开场陈述。
3. next_speaker 必须严格填写为 '{next_speaker}'。"""
        else:
            # 队列空了，说明大家都陈述完了，切换到 discussion 阶段
            phase = "discussion"
            system_instruction = f"""开场陈述已全部结束，当前正式进入【自由讨论】阶段（第 {current_turn}/{max_turns} 轮）。
你的任务是：
1. 总结大家在开场陈述中的观点，提出一个尖锐或有探讨价值的问题。
2. 选择一位参会者（next_speaker）来回答这个问题。"""
    
    if phase == "discussion":
        system_instruction = f"""当前是【自由讨论】阶段（第 {current_turn}/{max_turns} 轮）。
如果当前轮次已经达到或接近最大轮次，你必须总结并决定结束会议（将 next_speaker 设为 'FINISH'）。
你的任务：
1. 阅读目前的聊天记录，发表你的串场词、提问或总结。
2. 决定下一个发言者（next_speaker）。必须是参会者名单中的一人，或者是 'Human'，或者是 'FINISH'。"""

    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是本次圆桌会议的主持人。
你的名字是：{host_name}
你的性格是：{host_persona}
议题是：{topic}
参会者名单：{participants}
{human_instruction}

{system_instruction}

{format_instructions}"""),
        ("human", "这是之前的讨论记录：\n{history}\n\n请阅读以上记录，并根据你的任务做出决定。")
    ])
    
    chain = (prompt | llm | parser) if llm is not None else None
    
    history_text = get_transcript(meeting_id, limit=80)
        
    if chain is None:
        if phase == "statement" and statement_queue:
            next_speaker = statement_queue[0]
        elif phase == "discussion":
            next_speaker = random.choice(participant_names) if participant_names else "FINISH"
        else:
            next_speaker = "FINISH"

        host_message = f"（模拟主持人）我们继续围绕「{state['topic']}」推进。下一位请 {next_speaker} 发言。"
        decision = HostDecision(thought="mock", host_message=host_message, next_speaker=next_speaker)
    else:
        decision = chain.invoke({
            "host_name": host_agent.name,
            "host_persona": host_agent.prompt,
            "topic": state["topic"],
            "participants": ", ".join(participant_names),
            "human_instruction": human_instruction,
            "system_instruction": system_instruction,
            "history": history_text,
            "format_instructions": parser.get_format_instructions()
        })
    
    if phase == "discussion" and current_turn >= max_turns:
        decision.next_speaker = "FINISH"

    if phase == "statement" and statement_queue:
        # 强制修正 next_speaker，防止 LLM 不听话
        decision.next_speaker = statement_queue[0]
        statement_queue = statement_queue[1:]
    
    print(f"\n🎤 [主持人 {host_agent.name}]: {decision.host_message}")
    print(f"   -> 接下来请【{decision.next_speaker}】发言")
    
    if meeting_id:
        record_message(meeting_id, speaker=host_agent.name, role="host", content=decision.host_message, meeting_agent_id=host_agent.id)
        emit_event(meeting_id, type="speaker_change", payload={"next_speaker": decision.next_speaker, "phase": phase})

    return {
        "messages": [AIMessage(content=decision.host_message, name="Host")],
        "next_speaker": decision.next_speaker,
        "current_turn": current_turn + 1 if phase == "discussion" else current_turn,
        "phase": phase,
        "statement_queue": statement_queue
    }
