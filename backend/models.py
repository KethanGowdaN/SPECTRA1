from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from .db import Base
def now(): return datetime.now(timezone.utc)
class User(Base):
    __tablename__="users"
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(160),unique=True,index=True)
    name:Mapped[str]=mapped_column(String(120))
    role:Mapped[str]=mapped_column(String(24),index=True)
    password_hash:Mapped[str]=mapped_column(String(255))
    active:Mapped[bool]=mapped_column(Boolean,default=True)
    setter_code:Mapped[str|None]=mapped_column(String(30),nullable=True)
    centre_code:Mapped[str|None]=mapped_column(String(30),nullable=True)
class Question(Base):
    __tablename__="questions"
    qid:Mapped[str]=mapped_column(String(30),primary_key=True)
    topic:Mapped[str]=mapped_column(String(60),index=True)
    setter:Mapped[str]=mapped_column(String(30),index=True)
    difficulty:Mapped[int]=mapped_column(Integer)
    question_text:Mapped[str]=mapped_column(Text)
    option_a:Mapped[str]=mapped_column(Text); option_b:Mapped[str]=mapped_column(Text)
    option_c:Mapped[str]=mapped_column(Text); option_d:Mapped[str]=mapped_column(Text)
    answer:Mapped[str]=mapped_column(String(1))
class Paper(Base):
    __tablename__="papers"
    paper_id:Mapped[str]=mapped_column(String(30),primary_key=True)
    centre_code:Mapped[str]=mapped_column(String(30),index=True)
    status:Mapped[str]=mapped_column(String(24),default="sealed")
    release_at:Mapped[datetime]=mapped_column(DateTime(timezone=True))
    encrypted_blob:Mapped[str|None]=mapped_column(Text,nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class PaperItem(Base):
    __tablename__="paper_items"
    id:Mapped[int]=mapped_column(primary_key=True)
    paper_id:Mapped[str]=mapped_column(ForeignKey("papers.paper_id"),index=True)
    qid:Mapped[str]=mapped_column(ForeignKey("questions.qid"),index=True)
    pos:Mapped[int]=mapped_column(Integer)
    display_answer:Mapped[str]=mapped_column(String(1))
    __table_args__=(UniqueConstraint("paper_id","pos"),)
class Approval(Base):
    __tablename__="approvals"
    id:Mapped[int]=mapped_column(primary_key=True)
    paper_id:Mapped[str]=mapped_column(ForeignKey("papers.paper_id"),index=True)
    trustee_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
    approved:Mapped[bool]=mapped_column(Boolean,default=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    __table_args__=(UniqueConstraint("paper_id","trustee_id"),)
class AuditEvent(Base):
    __tablename__="audit_events"
    id:Mapped[int]=mapped_column(primary_key=True)
    actor_id:Mapped[int|None]=mapped_column(Integer,nullable=True)
    action:Mapped[str]=mapped_column(String(80))
    object_id:Mapped[str]=mapped_column(String(80))
    details:Mapped[str]=mapped_column(Text,default="{}")
    previous_hash:Mapped[str]=mapped_column(String(64))
    event_hash:Mapped[str]=mapped_column(String(64),unique=True)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class LeakReport(Base):
    __tablename__="leak_reports"
    id:Mapped[int]=mapped_column(primary_key=True)
    submitted_text:Mapped[str]=mapped_column(Text)
    result_json:Mapped[str]=mapped_column(Text)
    created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
