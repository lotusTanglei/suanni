from langchain_core.messages import AIMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import PydanticOutputParser
from app.core.state import RoundtableState, HostDecision
from app.core.llm_factory import create_chat_model

def host_facilitate(state: RoundtableState):
    """节点2：主持人控场，决定下一个发言人"""
    llm = create_chat_model(model_key=state["host_model_name"], temperature=0.7)
    
    participant_names = [p.name for p in state["participants"]]
    human_instruction = "当前有人类(Human)参与，你可以偶尔邀请 'Human' 发言。" if state["human_mode"] == "participant" else "人类目前是旁观者，不要邀请人类发言。"
    
    current_turn = state.get("current_turn", 0)
    max_turns = state.get("max_turns", 10)
    
    parser = PydanticOutputParser(pydantic_object=HostDecision)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是本次圆桌会议的主持人。
你的名字是：{host_name}
你的性格是：{host_persona}
议题是：{topic}
参会者名单：{participants}
{human_instruction}

当前讨论轮次: {current_turn}/{max_turns}
如果当前轮次已经达到或接近最大轮次，你必须总结并决定结束会议（将 next_speaker 设为 'FINISH'）。

你的任务：
1. 阅读目前的聊天记录。
2. 发表你的串场词、提问或总结（host_message）。
3. 决定下一个发言者（next_speaker）。必须是参会者名单中的一人，或者是 'Human'，或者是 'FINISH'（如果会议讨论已经充分或达到最大轮次，可以结束并生成最终报告）。

{format_instructions}"""),
        ("human", "这是之前的讨论记录：\n{history}\n\n请阅读以上记录，并根据你的任务做出决定。")
    ])
    
    chain = prompt | llm | parser
    
    history_text = "\n".join([f"[{m.name or '未知'}]: {m.content}" for m in state["messages"]])
    if not history_text:
        history_text = "（目前还没有人发言，会议刚刚开始）"
        
    decision = chain.invoke({
        "host_name": state["host_name"],
        "host_persona": state["host_persona"],
        "topic": state["topic"],
        "participants": ", ".join(participant_names),
        "human_instruction": human_instruction,
        "current_turn": current_turn,
        "max_turns": max_turns,
        "history": history_text,
        "format_instructions": parser.get_format_instructions()
    })
    
    if current_turn >= max_turns:
        decision.next_speaker = "FINISH"
    
    print(f"\n🎤 [主持人 {state['host_name']}]: {decision.host_message}")
    print(f"   -> 接下来请【{decision.next_speaker}】发言")
    
    return {
        "messages": [AIMessage(content=decision.host_message, name="Host")],
        "next_speaker": decision.next_speaker,
        "current_turn": current_turn + 1
    }
