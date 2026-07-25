import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from app.database import Base


def gen_id() -> str:
    return uuid.uuid4().hex


class TaskStatus(str, enum.Enum):
    PENDING = "PENDING"                # not yet reminded
    REMINDER_SENT = "REMINDER_SENT"     # email sent, awaiting reply
    WAITING_FOR_REPLY = "WAITING_FOR_REPLY"  # alias kept for lifecycle clarity in UI
    COMPLETED = "COMPLETED"             # user confirmed done -> DONE column


# Tasks are shown in only two dashboard columns: DO (anything not COMPLETED)
# and DONE (COMPLETED). PENDING/REMINDER_SENT/WAITING_FOR_REPLY all render in DO,
# with the exact status shown as a sub-label on the card.


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(String, primary_key=True, default=gen_id)
    title = Column(String, nullable=False, default="Untitled Meeting")
    source_type = Column(String, nullable=False)  # "transcript" | "audio" | "video" | "meet_link"
    meet_link = Column(String, nullable=True)
    raw_file_path = Column(String, nullable=True)

    transcript = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    decisions = Column(Text, nullable=True)   # JSON-encoded list of strings
    attendees = Column(Text, nullable=True)   # JSON-encoded list of strings
    next_steps = Column(Text, nullable=True)  # JSON-encoded list of strings
    mom_markdown = Column(Text, nullable=True)  # rendered Minutes of Meeting

    status = Column(String, default="processing")  # processing | ready | failed
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    tasks = relationship("Task", back_populates="meeting", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, default=gen_id)
    meeting_id = Column(String, ForeignKey("meetings.id"), nullable=False)

    task = Column(String, nullable=False)
    owner = Column(String, nullable=False, default="Unassigned")
    email = Column(String, nullable=True)
    deadline = Column(String, nullable=True)     # kept as free text ("Tomorrow", "2026-08-01")
    priority = Column(String, default="Medium")  # Low | Medium | High

    status = Column(SAEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)

    reminder_interval_minutes = Column(Integer, default=120)  # default: every 2 hours
    last_reminder_sent_at = Column(DateTime, nullable=True)
    next_reminder_at = Column(DateTime, nullable=True)
    reminders_sent_count = Column(Integer, default=0)

    confirm_token = Column(String, nullable=True, unique=True)  # signed token for email links

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    meeting = relationship("Meeting", back_populates="tasks")
