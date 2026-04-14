from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.core.state import RoundtableState
from datetime import datetime
from app.core.llm_factory import create_chat_model
from app.core.crypto import decrypt_api_key
from app.core.db import SessionLocal, Meeting, MeetingAgent, LLMProfile
from app.core.runtime import emit_event, get_transcript

def generate_document(state: RoundtableState):
    """节点5：会议结束，生成最终文档"""
    print("\n--- [会议结束，正在生成总结文档] ---")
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
            temperature=0.2,
            api_key=api_key,
            base_url=host_profile.base_url,
        )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一位专业的会议记录员。
请根据以下圆桌会议的讨论记录，整理出一份结构清晰、排版美观的 Markdown 格式的会议总结报告。
报告需要包含：
1. 会议议题与背景
2. 参会者及核心立场简介
3. 核心讨论观点摘要（按主题分类）
4. 最终得出的结论或共识"""),
        ("human", "这是本次圆桌会议的讨论记录：\n{history}\n\n请根据以上记录生成总结报告。")
    ])
    
    history_text = get_transcript(meeting_id, limit=200)
        
    if llm is None:
        content = f"# 圆桌会议总结\n\n## 议题\n{state['topic']}\n\n## 讨论摘要\n- （模拟）基于共享上下文形成初步共识\n\n## 关键讨论记录（截断）\n{history_text}\n"
        class _R:
            def __init__(self, c: str):
                self.content = c
        response = _R(content)
    else:
        chain = prompt | llm
        response = chain.invoke({"history": history_text})
    
    import os
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "reports")
    os.makedirs(reports_dir, exist_ok=True)
    filename = os.path.join(reports_dir, f"roundtable_report_{timestamp}.md")
    
    print(f"\n📄 最终产出文档已保存至 {filename}")
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(response.content)
        
    # 存入数据库
    if meeting_id:
        with SessionLocal() as db:
            meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
            if meeting:
                meeting.report = response.content
                meeting.status = "completed"
                db.commit()
        emit_event(meeting_id, type="status", payload={"status": "completed"})
        emit_event(meeting_id, type="report", payload={"report": response.content})
    
    return {"final_document": response.content}
