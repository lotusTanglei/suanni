from langchain_core.messages import HumanMessage
from app.core.state import RoundtableState
from app.core.runtime import pop_human_input, record_message, emit_event
from app.core.db import SessionLocal, MeetingAgent

def human_speak(state: RoundtableState):
    """节点4：人类发言"""
    meeting_id = state.get("meeting_id")
    user_input = pop_human_input(meeting_id) if meeting_id else None
    if not user_input:
        user_input = "(人类暂未输入)"
        if meeting_id:
            emit_event(meeting_id, type="status", payload={"status": "waiting_human"})
    print(f"\n🗣️ [Human]: {user_input}")

    if meeting_id:
        with SessionLocal() as db:
            agent = (
                db.query(MeetingAgent)
                .filter(MeetingAgent.meeting_id == meeting_id, MeetingAgent.kind == "human")
                .first()
            )
        record_message(meeting_id, speaker="Human", role="human", content=user_input, meeting_agent_id=agent.id if agent else None)
        
    return {
        "messages": [HumanMessage(content=user_input, name="Human")],
        "next_speaker": ""
    }
