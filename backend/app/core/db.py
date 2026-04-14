import os
import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

class LLMProfile(Base):
    __tablename__ = 'llm_profiles'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    provider = Column(String, nullable=False)
    model = Column(String, nullable=False)
    base_url = Column(String, nullable=True)
    api_key_encrypted = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

class Meeting(Base):
    __tablename__ = 'meetings'
    id = Column(Integer, primary_key=True, autoincrement=True)
    topic = Column(String, nullable=False)
    human_mode = Column(String, nullable=False, default="observer")
    max_turns = Column(Integer, nullable=False)
    status = Column(String, default="ongoing")
    created_at = Column(DateTime, default=datetime.now)
    report = Column(Text, nullable=True)

class MeetingAgent(Base):
    __tablename__ = 'meeting_agents'
    id = Column(Integer, primary_key=True, autoincrement=True)
    meeting_id = Column(Integer, ForeignKey('meetings.id'), nullable=False)
    llm_profile_id = Column(Integer, ForeignKey('llm_profiles.id'), nullable=True)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    is_host = Column(Integer, nullable=False, default=0)
    role_label = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    temperature = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

class Message(Base):
    __tablename__ = 'messages'
    id = Column(Integer, primary_key=True, autoincrement=True)
    meeting_id = Column(Integer, ForeignKey('meetings.id'), nullable=False)
    meeting_agent_id = Column(Integer, ForeignKey('meeting_agents.id'), nullable=True)
    speaker = Column(String, nullable=False)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)

class Event(Base):
    __tablename__ = 'events'
    id = Column(Integer, primary_key=True, autoincrement=True)
    meeting_id = Column(Integer, ForeignKey('meetings.id'), nullable=False)
    seq = Column(Integer, nullable=False)
    type = Column(String, nullable=False)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    @staticmethod
    def make_payload(payload: dict) -> str:
        return json.dumps(payload, ensure_ascii=False)

# 使用 SQLite 作为轻量级嵌入式数据库（作为 H2 在 Python 中的标准替代品）
db_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")
os.makedirs(db_dir, exist_ok=True)
db_path = os.path.join(db_dir, "roundtable_v4.db")

engine = create_engine(f'sqlite:///{db_path}', connect_args={"check_same_thread": False})
Base.metadata.create_all(engine)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
