"""
LLM analysis service. Sends the raw transcript to Google Gemini and asks for
a structured JSON extraction: summary, decisions, attendees, action items
(with owner/email/deadline/priority), and next steps.
"""
import json
import re
from typing import Any, Dict

import google.generativeai as genai

from app.config import settings

EXTRACTION_SYSTEM_PROMPT = """You are an expert executive assistant that turns raw meeting \
transcripts (which may mix English, Hindi, and Hinglish) into structured meeting records.

Read the transcript and return ONLY a single JSON object (no markdown fences, no commentary, \
no preamble) with EXACTLY this shape:

{
  "title": "short descriptive meeting title",
  "summary": "2-4 sentence summary of what the meeting was about",
  "attendees": ["Name1", "Name2"],
  "decisions": ["decision 1", "decision 2"],
  "next_steps": ["next step 1", "next step 2"],
  "tasks": [
    {
      "owner": "Person's name as mentioned in the transcript",
      "email": "" ,
      "task": "clear, concise description of the action item",
      "deadline": "deadline exactly as mentioned, or null if none was mentioned",
      "priority": "Low | Medium | High (estimate from urgency/language if not stated)"
    }
  ]
}

Rules:
- If no attendee names are given, infer speaker labels (e.g. "Speaker 1") only if nothing better exists.
- "email" should be an empty string unless an email address is explicitly mentioned in the transcript.
- Every task must have a non-empty "task" description and a best-guess "owner".
- If the transcript contains no action items, return an empty "tasks" array — do not invent tasks.
- Output valid JSON only. Do not wrap it in ```json fences.
"""

_configured = False


def _ensure_configured():
    global _configured
    if not _configured:
        if not settings.google_api_key:
            raise RuntimeError(
                "GOOGLE_API_KEY is not set. Get a free key at "
                "https://aistudio.google.com/apikey and add it to backend/.env."
            )
        genai.configure(api_key=settings.google_api_key)
        _configured = True


def _extract_json(text: str) -> Dict[str, Any]:
    """Best-effort extraction of a JSON object from the model's raw text output."""
    text = text.strip()
    # Strip accidental markdown fences if the model adds them anyway.
    text = re.sub(r"^```(json)?", "", text.strip())
    text = re.sub(r"```$", "", text.strip())
    text = text.strip()
    return json.loads(text)


def analyze_transcript(transcript: str) -> Dict[str, Any]:
    """
    Calls Gemini to analyze a transcript and returns a dict with keys:
    title, summary, attendees, decisions, next_steps, tasks (list of dicts).
    """
    _ensure_configured()

    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=EXTRACTION_SYSTEM_PROMPT,
        generation_config={
            "response_mime_type": "application/json",
            # Without this, Gemini's default output cap can truncate mid-JSON
            # on meetings with many action items (exactly the bug that
            # produced "Expecting ',' delimiter" JSON parse errors).
            "max_output_tokens": 8192,
        },
    )

    response = model.generate_content(f"Transcript:\n\n{transcript}\n\nReturn the JSON object now.")
    raw_text = response.text

    finish_reason = None
    try:
        finish_reason = response.candidates[0].finish_reason.name
    except (IndexError, AttributeError):
        pass

    if finish_reason == "MAX_TOKENS":
        raise RuntimeError(
            "Gemini's response was cut off before finishing (hit the max_output_tokens limit). "
            "Increase max_output_tokens in app/services/llm.py, or the meeting has an unusually "
            "large number of action items — consider trimming the transcript."
        )

    try:
        data = _extract_json(raw_text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"LLM did not return valid JSON: {e}\nRaw output:\n{raw_text}")

    data.setdefault("title", "Untitled Meeting")
    data.setdefault("summary", "")
    data.setdefault("attendees", [])
    data.setdefault("decisions", [])
    data.setdefault("next_steps", [])
    data.setdefault("tasks", [])
    return data


def render_mom_markdown(meeting_title: str, analysis: Dict[str, Any]) -> str:
    """Renders a professional Minutes of Meeting document in Markdown."""

    def bullet_list(items):
        if not items:
            return "_None recorded._"
        return "\n".join(f"- {item}" for item in items)

    def task_rows(tasks):
        if not tasks:
            return "_No action items extracted._"
        rows = ["| Owner | Task | Deadline | Priority |", "|---|---|---|---|"]
        for t in tasks:
            rows.append(
                f"| {t.get('owner', '-')} | {t.get('task', '-')} | "
                f"{t.get('deadline') or '-'} | {t.get('priority', 'Medium')} |"
            )
        return "\n".join(rows)

    return f"""# Minutes of Meeting: {meeting_title}

## Meeting Summary
{analysis.get('summary') or '_No summary available._'}

## Attendees
{bullet_list(analysis.get('attendees'))}

## Decisions
{bullet_list(analysis.get('decisions'))}

## Action Items
{task_rows(analysis.get('tasks'))}

## Next Steps
{bullet_list(analysis.get('next_steps'))}
"""
