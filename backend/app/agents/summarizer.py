from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from app.core.state import RoundtableState
from datetime import datetime
from app.core.llm_factory import get_chat_model

def generate_document(state: RoundtableState):
    """节点5：会议结束，生成最终文档"""
    print("\n--- [会议结束，正在生成总结文档] ---")
    llm = get_chat_model(role="summarizer", temperature=0.2)
    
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
    
    history_text = "\n".join([f"[{m.name or '未知'}]: {m.content}" for m in state["messages"]])
    if not history_text:
        history_text = "（本次会议没有讨论记录）"
        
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
    
    return {"final_document": response.content}
