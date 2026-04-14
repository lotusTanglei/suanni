from __future__ import annotations

import threading

from app.core.db import SessionLocal, Event, Message, MeetingAgent


_human_lock = threading.Lock()
_human_queue: dict[int, list[str]] = {}


def push_human_input(meeting_id: int, content: str) -> None:
    with _human_lock:
        q = _human_queue.get(meeting_id)
        if q is None:
            q = []
            _human_queue[meeting_id] = q
        q.append(content)


def pop_human_input(meeting_id: int) -> str | None:
    with _human_lock:
        q = _human_queue.get(meeting_id) or []
        if not q:
            return None
        return q.pop(0)


def _next_seq(db, meeting_id: int) -> int:
    last = db.query(Event).filter(Event.meeting_id == meeting_id).order_by(Event.seq.desc()).first()
    return (last.seq + 1) if last else 1


def emit_event(meeting_id: int, *, type: str, payload: dict) -> None:
    with SessionLocal() as db:
        seq = _next_seq(db, meeting_id)
        ev = Event(meeting_id=meeting_id, seq=seq, type=type, payload_json=Event.make_payload(payload))
        db.add(ev)
        db.commit()


def record_message(meeting_id: int, *, speaker: str, role: str, content: str, meeting_agent_id: int | None = None) -> None:
    with SessionLocal() as db:
        msg = Message(meeting_id=meeting_id, meeting_agent_id=meeting_agent_id, speaker=speaker, role=role, content=content)
        db.add(msg)
        db.commit()
        emit_payload = {
            "speaker": speaker,
            "role": role,
            "content": content,
            "timestamp": msg.timestamp.isoformat(),
        }
    emit_event(meeting_id, type="message", payload=emit_payload)


def upsert_meeting_agents(meeting_id: int, agents: list[dict]) -> None:
    with SessionLocal() as db:
        db.query(MeetingAgent).filter(MeetingAgent.meeting_id == meeting_id).delete()
        for a in agents:
            db.add(
                MeetingAgent(
                    meeting_id=meeting_id,
                    llm_profile_id=a.get("llm_profile_id"),
                    name=a.get("name"),
                    kind=a.get("kind"),
                    is_host=1 if a.get("is_host") else 0,
                    role_label=a.get("role_label"),
                    prompt=a.get("prompt") or "",
                    temperature=str(a.get("temperature") or ""),
                )
            )
        db.commit()
    emit_event(meeting_id, type="agents_assigned", payload={"agents": agents})


def get_transcript(meeting_id: int, *, limit: int = 50) -> str:
    with SessionLocal() as db:
        rows = (
            db.query(Message)
            .filter(Message.meeting_id == meeting_id)
            .order_by(Message.id.desc())
            .limit(limit)
            .all()
        )
    rows = list(reversed(rows))
    if not rows:
        return "（目前还没有人发言）"
    return "\n".join([f"[{m.speaker}]: {m.content}" for m in rows])
