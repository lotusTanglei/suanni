from typing import Annotated, List, Literal, TypedDict
import operator
from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage

class Participant(BaseModel):
    name: str = Field(description="参会者姓名")
    role_description: str = Field(description="参会者的详细身份、立场和专业背景设定")
    model_name: str = Field(description="该参会者使用的模型配置 key（来自 config/models.toml）", default="zhipu_glm4_flash")

class RecruitmentResult(BaseModel):
    participants: List[Participant] = Field(description="为本次圆桌会议招募的参会者列表（建议3-4人）")

class HostDecision(BaseModel):
    thought: str = Field(description="主持人的思考过程：总结当前进度，决定下一步让谁发言，或者是否该结束会议。")
    host_message: str = Field(description="主持人说的话（串场、提问、总结或请人发言）。")
    next_speaker: str = Field(description="下一个发言者的名字。如果是人类，填写 'Human'；如果会议该结束了并产出报告，填写 'FINISH'；否则填写某个参会者的名字。")

class RoundtableState(TypedDict):
    topic: str
    human_mode: Literal["observer", "participant"]
    max_turns: int
    current_turn: int

    host_name: str
    host_persona: str
    host_model_name: str
    participants: List[Participant]

    messages: Annotated[list[BaseMessage], operator.add]

    next_speaker: str

    final_document: str
