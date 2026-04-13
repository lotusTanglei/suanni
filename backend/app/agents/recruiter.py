import random
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from app.core.state import RoundtableState, RecruitmentResult
from app.core.llm_factory import get_chat_model, pick_model_key

def setup_and_recruit(state: RoundtableState):
    """节点1：随机抽取主持人，并由主持人根据议题招募参会者"""
    print("\n--- [初始化会议] ---")
    host_model_key = pick_model_key("host")
    llm = get_chat_model(role="host", model_key=host_model_key, temperature=0.7)
    
    host_personas = [
        ("张三", "一位幽默风趣、善于活跃气氛的资深媒体人"),
        ("李教授", "一位严谨求实、喜欢深度剖析的顶尖学者"),
        ("王总", "一位犀利直接、注重商业落地和效率的企业家")
    ]
    host_name, host_persona = random.choice(host_personas)
    print(f"🎤 随机抽取的主持人：{host_name} ({host_persona})")
    
    parser = PydanticOutputParser(pydantic_object=RecruitmentResult)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是 {host_name}，你的性格是：{host_persona}。你需要主持一场关于【{topic}】的圆桌会议。\n{format_instructions}"),
        ("human", "请根据议题，构思并招募 3-4 位不同立场或视角的参会者。要求身份设定详细且有冲突感。")
    ])
    
    chain = prompt | llm | parser
    
    result = chain.invoke({
        "host_name": host_name,
        "host_persona": host_persona,
        "topic": state["topic"],
        "format_instructions": parser.get_format_instructions()
    })
    
    print("👥 招募到的参会者：")
    participant_pool_key = None
    try:
        participant_pool_key = pick_model_key("participant")
    except Exception:
        participant_pool_key = None

    participants = []
    for p in result.participants:
        model_name = participant_pool_key or p.model_name
        participants.append(p.model_copy(update={"model_name": model_name}))
        print(f" - {p.name}: {p.role_description}")
        
    return {
        "host_name": host_name,
        "host_persona": host_persona,
        "host_model_name": host_model_key,
        "participants": participants,
        "messages": [],
        "current_turn": 0
    }
