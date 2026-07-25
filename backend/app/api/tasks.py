from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, TaskStatus
from app.schemas import TaskOut, TaskUpdate
from app.services.reminder import schedule_first_reminder, mark_completed

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(db: Session = Depends(get_db)):
    """Used by the dashboard to populate the DO / DONE columns."""
    return db.query(Task).order_by(Task.created_at.desc()).all()


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(task_id: str, payload: TaskUpdate, db: Session = Depends(get_db)):
    """Edit a task: owner, email, deadline, priority, reminder interval, or status."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    data = payload.model_dump(exclude_unset=True)
    interval_changed = "reminder_interval_minutes" in data and data["reminder_interval_minutes"] != task.reminder_interval_minutes
    status_changed_to_completed = data.get("status") == TaskStatus.COMPLETED.value

    for field, value in data.items():
        if field == "status":
            setattr(task, field, TaskStatus(value))
        else:
            setattr(task, field, value)

    if status_changed_to_completed:
        mark_completed(task)
    elif interval_changed:
        schedule_first_reminder(task)

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}")
def delete_task(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"ok": True}
