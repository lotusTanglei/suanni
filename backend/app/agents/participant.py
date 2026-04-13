from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.core.state import RoundtableState
from app.core.llm_factory import create_chat_model

def participant_speak(state: RoundtableState):
    """节点3：被点名的 AI 参会者发言"""
    speaker_name = state["next_speaker"]
    speaker = next((p for p in state["participants"] if p.name == speaker_name), None)
    speaker_role = speaker.role_description if speaker else "参会者"
    model_key = speaker.model_name if speaker else None
    from app.core.llm_factory import pick_model_key
    if not model_key:
        try:
            model_key = pick_model_key("participant")
        except Exception:
            pass
    llm = create_chat_model(model_key=model_key, temperature=0.8)
    
    from langchain_core.messages import HumanMessage
    
    # 智谱 API 对 message 的顺序和角色有严格要求，最好把历史记录拼接成一个 HumanMessage
    history_text = "\n".join([f"[{m.name or '未知'}]: {m.content}" for m in state["messages"]])
    if not history_text:
        history_text = "（目前还没有人发言）"
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是圆桌会议的参会者。
你的名字是：{name}
你的身份设定是：{role}
会议议题是：{topic}

语言要符合你的人设，直接给出你的发言，不要有多余的解释。"""),
        ("human", "这是之前的讨论记录：\n{history}\n\n现在轮到你发言了。")
    ])
    
    chain = prompt | llm
    
    response = chain.invoke({
        "name": speaker_name,
        "role": speaker_role,
        "topic": state["topic"],
        "history": history_text
    })
    
    print(f"\n🗣️ [{speaker_name}]: {response.content}")
    
    return {
        "messages": [AIMessage(content=response.content, name=speaker_name)],
        "next_speaker": ""
    }
