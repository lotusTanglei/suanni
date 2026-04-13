from langgraph.graph import StateGraph, START, END
from app.core.state import RoundtableState
from app.agents.recruiter import setup_and_recruit
from app.agents.host import host_facilitate
from app.agents.participant import participant_speak
from app.agents.human import human_speak
from app.agents.summarizer import generate_document

def route_next(state: RoundtableState) -> str:
    """根据主持人的决定，路由到下一个节点"""
    speaker = state["next_speaker"]
    if speaker == "FINISH":
        return "generate_document"
    elif speaker == "Human":
        return "human_node"
    else:
        # 兜底：如果主持人点名不存在的人，强制退回给主持人
        valid_names = [p.name for p in state["participants"]]
        if speaker not in valid_names:
            print(f"⚠️ 主持人点错了名({speaker})，重新回到主持人控场。")
            return "host_node"
        return "participant_node"

def build_graph() -> StateGraph:
    workflow = StateGraph(RoundtableState)

    # 添加节点
    workflow.add_node("setup_and_recruit", setup_and_recruit)
    workflow.add_node("host_node", host_facilitate)
    workflow.add_node("participant_node", participant_speak)
    workflow.add_node("human_node", human_speak)
    workflow.add_node("generate_document", generate_document)

    # 添加边 (流程控制)
    workflow.add_edge(START, "setup_and_recruit")
    workflow.add_edge("setup_and_recruit", "host_node")

    # 条件路由：主持人说完后，决定谁接着说
    workflow.add_conditional_edges(
        "host_node",
        route_next,
        {
            "generate_document": "generate_document",
            "human_node": "human_node",
            "participant_node": "participant_node",
            "host_node": "host_node" # 容错
        }
    )

    # 参会者或人类说完后，交回给主持人控场
    workflow.add_edge("participant_node", "host_node")
    workflow.add_edge("human_node", "host_node")

    # 文档生成后结束
    workflow.add_edge("generate_document", END)

    return workflow.compile()