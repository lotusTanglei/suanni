from __future__ import annotations

import threading
import traceback

from app.graph import build_graph
from app.core.db import SessionLocal, Meeting, MeetingAgent
from app.core.state import Participant
from app.core.runtime import emit_event


_lock = threading.Lock()
_threads: dict[int, threading.Thread] = {}


def start_meeting_runner(meeting_id: int) -> None:
    with _lock:
        existing = _threads.get(meeting_id)
        if existing and existing.is_alive():
            return

        t = threading.Thread(
            target=_run_meeting,
            args=(meeting_id,),
            daemon=True,
            name=f"meeting-{meeting_id}",
        )
        _threads[meeting_id] = t
        t.start()


def _run_meeting(meeting_id: int) -> None:
    try:
        with SessionLocal() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if not meeting:
                raise RuntimeError("meeting not found")
            meeting.status = "running"
            topic = meeting.topic
            human_mode = meeting.human_mode
            max_turns = meeting.max_turns
            db.commit()
        emit_event(meeting_id, type="status", payload={"status": "running"})

        with SessionLocal() as db:
            agents = db.query(MeetingAgent).filter(MeetingAgent.meeting_id == meeting_id).all()
        host = next((a for a in agents if a.is_host == 1 or a.kind == "host"), None)
        participants = [a for a in agents if a.kind == "participant"]
        if not host or not participants:
            raise RuntimeError("meeting_agents 未准备好（缺少 host 或 participants）")

        app = build_graph()

        initial_state = {
            "meeting_id": meeting_id,
            "topic": topic,
            "human_mode": human_mode,
            "max_turns": max_turns,
            "current_turn": 1,
            "host_name": host.name,
            "host_persona": host.role_label,
            "messages": [],
            "next_speaker": "",
            "phase": "statement",
            "statement_queue": [p.name for p in participants],
            "participants": [Participant(name=p.name, role_description=p.role_label) for p in participants],
        }

        for _ in app.stream(initial_state, {"recursion_limit": 200}):
            pass
    except Exception as e:
        with SessionLocal() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if meeting:
                meeting.status = "error"
                db.commit()
        emit_event(
            meeting_id,
            type="error",
            payload={"message": str(e), "trace": traceback.format_exc(limit=20)},
        )
