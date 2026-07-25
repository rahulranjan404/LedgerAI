from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, TaskStatus
from app.services.reminder import mark_completed, mark_still_working
from app.services.security import verify_confirm_token

router = APIRouter(prefix="/api", tags=["confirm"])


def _page(title: str, message: str, ok: bool = True) -> HTMLResponse:
    color = "#16a34a" if ok else "#dc2626"
    html = f"""
    <html>
      <head><title>{title}</title></head>
      <body style="font-family: Arial, sans-serif; display:flex; align-items:center; justify-content:center; height:100vh; margin:0; background:#f9fafb;">
        <div style="text-align:center; padding:32px; border:1px solid #e5e7eb; border-radius:12px; background:white;">
          <h2 style="color:{color};">{title}</h2>
          <p style="color:#374151;">{message}</p>
        </div>
      </body>
    </html>
    """
    return HTMLResponse(content=html)


@router.get("/confirm", response_class=HTMLResponse)
def confirm_task(token: str, db: Session = Depends(get_db)):
    """
    Public endpoint hit when a user clicks "Yes Completed" or "Still Working"
    in a reminder email. No login required — the signed token authorizes
    exactly one task + decision.
    """
    result = verify_confirm_token(token)
    if not result:
        return _page("Link expired or invalid", "This confirmation link is no longer valid.", ok=False)

    task_id, decision = result
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return _page("Task not found", "This task may have been deleted.", ok=False)

    if task.status == TaskStatus.COMPLETED:
        return _page("Already completed", f'"{task.task}" was already marked as completed. Thanks!')

    if decision == "yes":
        mark_completed(task)
        db.commit()
        return _page("Marked as completed 🎉", f'"{task.task}" has been moved to DONE. Reminders have stopped.')
    else:
        mark_still_working(task)
        db.commit()
        return _page("Got it — still in progress", f'We\'ll check back on "{task.task}" again soon.')
