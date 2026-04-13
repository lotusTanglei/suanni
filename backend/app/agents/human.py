from langchain_core.messages import HumanMessage
from app.core.state import RoundtableState

def human_speak(state: RoundtableState):
    """节点4：人类发言"""
    print("\n🙋 [人类参会者，请发言 (输入为空则跳过)]: ")
    user_input = input("> ")
    if not user_input.strip():
        user_input = "(沉默，让其他人继续)"
        print("🗣️ [Human]: (沉默)")
    else:
        print(f"🗣️ [Human]: {user_input}")
        
    return {
        "messages": [HumanMessage(content=user_input, name="Human")],
        "next_speaker": ""
    }