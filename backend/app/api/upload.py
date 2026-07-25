import json
import logging
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Meeting, Task
from app.schemas import MeetingOut, TranscriptSubmission
from app.services import llm, transcription
from app.services.reminder import schedule_first_reminder

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/meetings", tags=["meetings"])

UPLOAD_DIR = Path("uploaded_files")
UPLOAD_DIR.mkdir(exist_ok=True)


def _process_meeting_sync(meeting_id: str) -> None:
    """
    Runs transcription (if needed) + LLM analysis + task creation for a
    meeting, updating its status as it goes. Designed to run in a
    BackgroundTask so the upload endpoint returns immediately.
    """
    from app.database import SessionLocal  # local import to avoid circulars in workers

    db = SessionLocal()
    try:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            return

        try:
            if not meeting.transcript and meeting.raw_file_path:
                meeting.transcript = transcription.transcribe_audio_file(meeting.raw_file_path)
                db.commit()

            if not meeting.transcript:
                raise RuntimeError("No transcript available to analyze.")

            analysis = llm.analyze_transcript(meeting.transcript)

            meeting.title = analysis.get("title") or meeting.title
            meeting.summary = analysis.get("summary")
            meeting.decisions = json.dumps(analysis.get("decisions") or [])
            meeting.attendees = json.dumps(analysis.get("attendees") or [])
            meeting.next_steps = json.dumps(analysis.get("next_steps") or [])
            meeting.mom_markdown = llm.render_mom_markdown(meeting.title, analysis)

            for t in analysis.get("tasks", []):
                task = Task(
                    meeting_id=meeting.id,
                    task=t.get("task", "Untitled task"),
                    owner=t.get("owner") or "Unassigned",
                    email=t.get("email") or None,
                    deadline=t.get("deadline"),
                    priority=t.get("priority") or "Medium",
                    reminder_interval_minutes=120,  # explicit default; the DB column
                    # default alone isn't applied until flush, and schedule_first_reminder()
                    # needs a real int right away to compute next_reminder_at.
                )
                schedule_first_reminder(task)
                db.add(task)

            meeting.status = "ready"
            db.commit()
        except Exception as e:
            logger.exception("Failed to process meeting %s", meeting_id)
            meeting.status = "failed"
            meeting.error_message = str(e)
            db.commit()
    finally:
        db.close()


@router.post("/transcript", response_model=MeetingOut)
def submit_transcript(payload: TranscriptSubmission, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Option: user pastes/uploads a transcript directly (fastest path, no Whisper needed)."""
    meeting = Meeting(
        title=payload.title or "Untitled Meeting",
        source_type="transcript",
        meet_link=payload.meet_link,
        transcript=payload.transcript,
        status="processing",
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)

    background_tasks.add_task(_process_meeting_sync, meeting.id)
    return _to_meeting_out(meeting)


@router.post("/upload", response_model=MeetingOut)
def upload_recording(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form("Untitled Meeting"),
    meet_link: str = Form(None),
    db: Session = Depends(get_db),
):
    """Option: user uploads an audio/video recording; Whisper transcribes it."""
    ext = Path(file.filename).suffix.lower()
    saved_name = f"{uuid.uuid4().hex}{ext}"
    saved_path = UPLOAD_DIR / saved_name

    with open(saved_path, "wb") as f:
        f.write(file.file.read())

    source_type = "video" if ext in {".mp4", ".mov", ".webm"} else "audio"

    meeting = Meeting(
        title=title,
        source_type=source_type,
        meet_link=meet_link,
        raw_file_path=str(saved_path),
        status="processing",
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)

    background_tasks.add_task(_process_meeting_sync, meeting.id)
    return _to_meeting_out(meeting)


@router.post("/meet-link", response_model=MeetingOut)
def submit_meet_link(meet_link: str = Form(...), title: str = Form("Untitled Meeting"), db: Session = Depends(get_db)):
    """
    Records a Google Meet link for reference. NOTE: automatically joining and
    recording a live Google Meet requires a bot/browser-automation service
    (e.g. a headless Chrome participant) that is out of scope for this MVP —
    see README. This endpoint just stores the link; use /upload or
    /transcript once you have the recording or transcript.
    """
    meeting = Meeting(
        title=title,
        source_type="meet_link",
        meet_link=meet_link,
        status="processing",
        error_message="Waiting for recording or transcript upload — auto-join is not implemented in this MVP.",
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return _to_meeting_out(meeting)


def _to_meeting_out(meeting: Meeting) -> MeetingOut:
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
