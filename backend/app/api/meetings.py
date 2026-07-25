import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Meeting
from app.schemas import MeetingOut, MeetingSummary

router = APIRouter(prefix="/api/meetings", tags=["meetings"])


@router.get("", response_model=list[MeetingSummary])
def list_meetings(db: Session = Depends(get_db)):
    meetings = db.query(Meeting).order_by(Meeting.created_at.desc()).all()
    return [
        MeetingSummary(
            id=m.id,
            title=m.title,
            source_type=m.source_type,
            status=m.status,
            created_at=m.created_at,
            task_count=len(m.tasks),
        )
        for m in meetings
    ]


@router.get("/{meeting_id}", response_model=MeetingOut)
def get_meeting(meeting_id: str, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return MeetingOut(
        id=meeting.id,
        title=meeting.title,
        source_type=meeting.source_type,
        status=meeting.status,
        error_message=meeting.error_message,
        summary=meeting.summary,
        decisions=json.loads(meeting.decisions) if meeting.decisions else [],
        attendees=json.loads(meeting.attendees) if meeting.attendees else [],
        next_steps=json.loads(meeting.next_steps) if meeting.next_steps else [],
        mom_markdown=meeting.mom_markdown,
        transcript=meeting.transcript,
        created_at=meeting.created_at,
        tasks=meeting.tasks,
    )
