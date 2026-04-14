from __future__ import annotations

import asyncio
import json
import random
from datetime import datetime
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.crypto import CryptoError, decrypt_api_key, encrypt_api_key
from app.core.db import SessionLocal, Meeting, Event, LLMProfile, MeetingAgent
from app.core.runtime import push_human_input, emit_event, upsert_meeting_agents
from app.core.llm_factory import create_chat_model, LLMConfigError
from app.service.runner import start_meeting_runner


app = FastAPI(title="AI Roundtable API", version="0.1.0")


class LLMProfileOut(BaseModel):
    id: int
    name: str
    provider: str
    model: str
    base_url: str | None
    has_key: bool
    created_at: str
    updated_at: str


class CreateLLMProfileRequest(BaseModel):
    name: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    base_url: str | None = None
    api_key: str = Field(min_length=1)


class UpdateLLMProfileRequest(BaseModel):
    name: str | None = None
    provider: str | None = None
    model: str | None = None
    base_url: str | None = None
    api_key: str | None = None


class CreateMeetingRequest(BaseModel):
    topic: str = Field(min_length=1)
    human_mode: str = Field(default="observer")
    max_turns: int = Field(default=10, ge=1, le=200)
    llm_profile_ids: list[int] | None = None
    invites: list[dict] | None = None
    host_llm_profile_id: int | None = None


class CreateMeetingResponse(BaseModel):
    meeting_id: int


class HumanMessageRequest(BaseModel):
    content: str = Field(min_length=1)


def _profile_out(p: LLMProfile) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "provider": p.provider,
        "model": p.model,
        "base_url": p.base_url,
        "has_key": bool(p.api_key_encrypted),
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat(),
    }


@app.get("/api/llms", response_model=list[LLMProfileOut])
def list_llms():
    with SessionLocal() as db:
        rows = db.query(LLMProfile).order_by(LLMProfile.id.desc()).all()
    return [_profile_out(r) for r in rows]


@app.post("/api/llms", response_model=LLMProfileOut)
def create_llm(req: CreateLLMProfileRequest):
    try:
        encrypted = encrypt_api_key(req.api_key)
    except CryptoError as e:
        raise HTTPException(status_code=400, detail=str(e))

    with SessionLocal() as db:
        now = datetime.now()
        row = LLMProfile(
            name=req.name,
            provider=req.provider,
            model=req.model,
            base_url=req.base_url,
            api_key_encrypted=encrypted,
            created_at=now,
            updated_at=now,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return _profile_out(row)


@app.patch("/api/llms/{llm_id}", response_model=LLMProfileOut)
def update_llm(llm_id: int, req: UpdateLLMProfileRequest):
    with SessionLocal() as db:
        row = db.query(LLMProfile).filter(LLMProfile.id == llm_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="llm not found")

        if req.name is not None:
            row.name = req.name
        if req.provider is not None:
            row.provider = req.provider
        if req.model is not None:
            row.model = req.model
        if req.base_url is not None:
            row.base_url = req.base_url
        if req.api_key is not None:
            try:
                row.api_key_encrypted = encrypt_api_key(req.api_key)
            except CryptoError as e:
                raise HTTPException(status_code=400, detail=str(e))

        row.updated_at = datetime.now()
        db.commit()
        db.refresh(row)
        return _profile_out(row)


@app.delete("/api/llms/{llm_id}")
def delete_llm(llm_id: int):
    with SessionLocal() as db:
        row = db.query(LLMProfile).filter(LLMProfile.id == llm_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="llm not found")
        db.delete(row)
        db.commit()
    return {"ok": True}


def _default_role_plan_with_slots(topic: str, profiles_by_id: dict[int, dict], invites: list[dict], host_id: int) -> list[dict]:
    host_prompt = (
        "你是本次圆桌会议的主持人。你的任务：控场、提问、总结，并决定下一位发言者；"
        "第一轮请按顺序邀请每位参会者进行开场陈述，随后进入自由讨论，直至达成会议目的或达到轮次上限。"
    )
    participant_prompt = "你是圆桌会议参会者：先做开场陈述（明确立场与论据），后续在自由讨论阶段回应主持人问题并与他人辩论，推动达成会议目的。"

    agents: list[dict] = []
    for inv in invites:
        pid = int(inv["llm_profile_id"])
        slots = int(inv.get("slots") or 1)
        p = profiles_by_id[pid]
        for i in range(slots):
            is_host = pid == host_id and i == 0
            name = p["name"] if slots == 1 else f"{p['name']}#{i+1}"
            agents.append(
                {
                    "llm_profile_id": pid,
                    "name": name,
                    "kind": "host" if is_host else "participant",
                    "is_host": is_host,
                    "role_label": "主持人" if is_host else f"参会者{'' if slots == 1 else f'-{i+1}'}",
                    "prompt": host_prompt if is_host else participant_prompt,
                    "temperature": "0.7" if is_host else "0.8",
                    "llm_name": f"{p['provider']}:{p['model']}",
                }
            )
    return agents


@app.post("/api/meetings", response_model=CreateMeetingResponse)
def create_meeting(req: CreateMeetingRequest) -> CreateMeetingResponse:
    if not req.llm_profile_ids and not req.invites:
        raise HTTPException(status_code=400, detail="缺少 llm_profile_ids 或 invites")

    invites = req.invites or [{"llm_profile_id": i, "slots": 1} for i in (req.llm_profile_ids or [])]
    if not isinstance(invites, list) or not invites:
        raise HTTPException(status_code=400, detail="invites 不能为空")
    distinct_ids = list({int(i["llm_profile_id"]) for i in invites})
    if len(distinct_ids) < 2:
        raise HTTPException(status_code=400, detail="至少需要 2 个不同的 LLM")

    with SessionLocal() as db:
        profiles = db.query(LLMProfile).filter(LLMProfile.id.in_(distinct_ids)).all()
        if len(profiles) != len(set(distinct_ids)):
            raise HTTPException(status_code=400, detail="部分 llm_profile_id 不存在")
        for p in profiles:
            if not p.api_key_encrypted:
                raise HTTPException(status_code=400, detail=f"LLM({p.id}) 缺少 api_key")

        meeting = Meeting(topic=req.topic, human_mode=req.human_mode, max_turns=req.max_turns, status="recruiting")
        db.add(meeting)
        db.commit()
        db.refresh(meeting)
        meeting_id = meeting.id
        profiles_data = [
            {
                "id": p.id,
                "name": p.name,
                "provider": p.provider,
                "model": p.model,
                "base_url": p.base_url,
                "api_key_encrypted": p.api_key_encrypted,
            }
            for p in profiles
        ]

    profiles_by_id = {p["id"]: p for p in profiles_data}
    host_id = req.host_llm_profile_id if req.host_llm_profile_id in profiles_by_id else random.choice(list(profiles_by_id.keys()))
    host_profile = profiles_by_id[host_id]
    emit_event(meeting_id, type="status", payload={"status": "recruiting"})
    emit_event(meeting_id, type="host_selected", payload={"llm_profile_id": host_profile["id"], "name": host_profile["name"]})

    # 角色分配：优先用 host LLM 输出结构化 JSON；失败则回退默认
    single_role_per_llm = all(int(i.get("slots") or 1) == 1 for i in invites)
    agents_payload = None
    if single_role_per_llm and (host_profile.get("provider") or "").lower() != "mock":
        try:
            api_key = decrypt_api_key(host_profile["api_key_encrypted"])
            llm = create_chat_model(model=host_profile["model"], temperature=0.3, api_key=api_key, base_url=host_profile["base_url"])
            from langchain_core.prompts import ChatPromptTemplate
            from langchain_core.output_parsers import PydanticOutputParser
            from pydantic import BaseModel as PBaseModel

            class _Assignment(PBaseModel):
                llm_profile_id: int
                role_label: str
                prompt: str
                temperature: float

            class _Plan(PBaseModel):
                assignments: list[_Assignment]

            parser = PydanticOutputParser(pydantic_object=_Plan)
            prompt = ChatPromptTemplate.from_messages(
                [
                    (
                        "system",
                        "你是圆桌会议主持人，需要为每个参会 LLM 分配角色、提示词与温度参数。"
                        "必须输出可解析的 JSON。\n{format_instructions}",
                    ),
                    (
                        "human",
                        "议题：{topic}\n"
                        "候选 LLM 列表（id + name + provider:model）：\n{llms}\n\n"
                        "要求：\n"
                        "1) 给每个 llm_profile_id 分配 role_label/prompt/temperature；\n"
                        "2) prompt 要让该角色在第一轮做开场陈述，后续参与讨论并推动达成会议目的；\n"
                        "3) temperature 在 0~1 之间。\n",
                    ),
                ]
            )
            chain = prompt | llm | parser
            llms_text = "\n".join([f"- {p['id']} {p['name']} ({p['provider']}:{p['model']})" for p in profiles_data])
            plan = chain.invoke({"topic": req.topic, "llms": llms_text, "format_instructions": parser.get_format_instructions()})

            assigned = {a.llm_profile_id: a for a in plan.assignments}
            if any(p["id"] not in assigned for p in profiles_data):
                raise ValueError("host 输出缺失部分 llm_profile_id")

            agents_payload = []
            for p in profiles_data:
                a = assigned[p["id"]]
                agents_payload.append(
                    {
                        "llm_profile_id": p["id"],
                        "name": p["name"],
                        "kind": "host" if p["id"] == host_profile["id"] else "participant",
                        "is_host": p["id"] == host_profile["id"],
                        "role_label": a.role_label if p["id"] != host_profile["id"] else "主持人",
                        "prompt": a.prompt,
                        "temperature": str(a.temperature),
                        "llm_name": f"{p['provider']}:{p['model']}",
                    }
                )
        except (CryptoError, LLMConfigError, Exception):
            agents_payload = None

    if agents_payload is None:
        agents_payload = _default_role_plan_with_slots(req.topic, profiles_by_id, invites, host_id)

    if req.human_mode == "participant":
        agents_payload.append(
            {
                "llm_profile_id": None,
                "name": "Human",
                "kind": "human",
                "is_host": False,
                "role_label": "参会者",
                "prompt": "",
                "temperature": "0.0",
                "llm_name": "Human",
            }
        )

    upsert_meeting_agents(meeting_id, agents_payload)

    start_meeting_runner(meeting_id)
    return CreateMeetingResponse(meeting_id=meeting_id)


@app.get("/api/meetings/{meeting_id}")
def get_meeting(meeting_id: int):
    with SessionLocal() as db:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            raise HTTPException(status_code=404, detail="meeting not found")

        agents = db.query(MeetingAgent).filter(MeetingAgent.meeting_id == meeting_id).all()
        host = next((a for a in agents if a.kind == "host"), None)
        participants = [a for a in agents if a.kind == "participant"]

        profiles = {p.id: p for p in db.query(LLMProfile).filter(LLMProfile.id.in_([a.llm_profile_id for a in agents if a.llm_profile_id])).all()}

        return {
            "meeting_id": meeting_id,
            "topic": meeting.topic,
            "max_turns": meeting.max_turns,
            "status": meeting.status,
            "host": None
            if not host
            else {
                "name": host.name,
                "llm_name": f"{profiles[host.llm_profile_id].provider}:{profiles[host.llm_profile_id].model}" if host.llm_profile_id in profiles else None,
                "llm_profile_id": host.llm_profile_id,
                "role": host.role_label,
                "prompt": host.prompt,
                "temperature": host.temperature,
            },
            "participants": [
                {
                    "name": p.name,
                    "llm_name": f"{profiles[p.llm_profile_id].provider}:{profiles[p.llm_profile_id].model}" if p.llm_profile_id in profiles else None,
                    "llm_profile_id": p.llm_profile_id,
                    "role": p.role_label,
                    "prompt": p.prompt,
                    "temperature": p.temperature,
                }
                for p in participants
            ],
            "report": meeting.report,
        }


@app.post("/api/meetings/{meeting_id}/messages")
def post_human_message(meeting_id: int, req: HumanMessageRequest):
    with SessionLocal() as db:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            raise HTTPException(status_code=404, detail="meeting not found")
    push_human_input(meeting_id, req.content)
    return {"ok": True}


async def _event_stream(meeting_id: int, since: int) -> AsyncIterator[str]:
    last = since
    while True:
        with SessionLocal() as db:
            events = (
                db.query(Event)
                .filter(Event.meeting_id == meeting_id, Event.seq > last)
                .order_by(Event.seq.asc())
                .limit(100)
                .all()
            )

        if events:
            for ev in events:
                last = ev.seq
                yield f"event: {ev.type}\n"
                yield f"data: {ev.payload_json}\n\n"
        else:
            yield "event: ping\n"
            yield f"data: {json.dumps({'ts': asyncio.get_event_loop().time()})}\n\n"

        await asyncio.sleep(0.2)


@app.get("/api/meetings/{meeting_id}/events")
def sse_events(meeting_id: int, since: int = 0):
    with SessionLocal() as db:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            raise HTTPException(status_code=404, detail="meeting not found")

    return StreamingResponse(_event_stream(meeting_id, since), media_type="text/event-stream")


# 临时兼容（旧路径）：会在前端切换完成后删除
@app.get("/api/sessions/{session_id}")
def get_session_compat(session_id: int):
    return get_meeting(session_id)


@app.post("/api/sessions/{session_id}/messages")
def post_human_message_compat(session_id: int, req: HumanMessageRequest):
    return post_human_message(session_id, req)


@app.get("/api/sessions/{session_id}/events")
def sse_events_compat(session_id: int, since: int = 0):
    return sse_events(session_id, since)
