from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    meeting_id: str
    task: str
    owner: str
    email: Optional[str] = None
    deadline: Optional[str] = None
    priority: str
    status: str
    reminder_interval_minutes: int
    last_reminder_sent_at: Optional[datetime] = None
    next_reminder_at: Optional[datetime] = None
    reminders_sent_count: int
    created_at: datetime
    completed_at: Optional[datetime] = None


class TaskUpdate(BaseModel):
    task: Optional[str] = None
    owner: Optional[str] = None
    email: Optional[str] = None
    deadline: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    reminder_interval_minutes: Optional[int] = None


class MeetingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    source_type: str
    status: str
    error_message: Optional[str] = None
    summary: Optional[str] = None
    decisions: Optional[List[str]] = None
    attendees: Optional[List[str]] = None
    next_steps: Optional[List[str]] = None
    mom_markdown: Optional[str] = None
    transcript: Optional[str] = None
    created_at: datetime
    tasks: List[TaskOut] = []


class MeetingSummary(BaseModel):
    """Lightweight version for list views (no full transcript/MoM)."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    source_type: str
    status: str
    created_at: datetime
    task_count: int = 0


class TranscriptSubmission(BaseModel):
    title: Optional[str] = "Untitled Meeting"
    transcript: str
    meet_link: Optional[str] = None
