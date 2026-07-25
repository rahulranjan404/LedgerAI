# Ledger — AI Meeting & Follow-up Agent (MVP)

Turns a meeting transcript or recording into Minutes of Meeting, extracts action
items with an LLM, and automatically emails assignees on a schedule until they
confirm the work is done.

```
Transcript / Recording → local Whisper (if audio) → Gemini extraction → MoM + Tasks
                                                                      │
                                                                      ▼
                                                      Dashboard (DO / DONE columns)
                                                                      │
                                                                      ▼
                                              APScheduler → reminder email → user clicks
                                                       Yes ─────────────► DONE, reminders stop
                                                       No  ─────────────► next reminder scheduled
```

## What's implemented vs. scoped out

This is a genuine working MVP, not a mock. A few things from the original brief
are intentionally scoped out or simplified — here's exactly what and why:

| Feature | Status |
|---|---|
| Paste transcript / upload audio or video | ✅ Fully working |
| Whisper transcription (English / Hindi / Hinglish) | ✅ Working — runs **locally** via the open-source `openai-whisper` package (auto language detection), no API key or per-minute cost |
| LLM extraction → summary, decisions, tasks, owner, deadline, priority | ✅ Working via **Google Gemini** (free tier, no credit card) |
| Minutes of Meeting generation | ✅ Working (rendered as Markdown, viewable per meeting) |
| Dashboard with DO / DONE columns | ✅ Working, auto-refreshes every 15s |
| Per-task reminder interval (hours/minutes) | ✅ Working, editable inline |
| Scheduled reminder emails | ✅ Working via **Brevo's HTTP API** + APScheduler background job (not raw SMTP — most free hosts, including Render, block outbound SMTP ports entirely) |
| Email "Yes Completed" / "Still Working" buttons | ✅ Working — real links to a backend confirm endpoint, no login needed |
| Auto-join a live Google Meet and record it | ❌ Not implemented. Doing this properly requires a headless-browser "bot" that joins as a participant, captures audio, and handles Meet's UI — a separate infra project on its own (e.g. Recall.ai's Meeting Bot API, or building one yourself with headless Chrome + virtual audio routing). The UI lets you paste a Meet link for reference and then upload the recording/transcript once you have it. |
| Speaker diarization | ❌ Not implemented (local Whisper doesn't provide it). Transcript is treated as one stream. Swap in `pyannote.audio` locally if you need per-speaker labels. |
| Google OAuth / accounts | ❌ Not implemented — single-tenant MVP, no login |

## Architecture

```
backend/   FastAPI + Supabase Postgres (SQLAlchemy) + APScheduler
  app/
    api/          route handlers (meetings, tasks, upload, confirm)
    services/      transcription.py, llm.py, email_service.py, reminder.py, security.py
    models.py      Meeting, Task ORM models
    scheduler.py   background job that fires due reminders
    main.py        FastAPI app wiring

frontend/  Next.js 14 (App Router) + TypeScript + Tailwind
  app/
    page.tsx               landing page
    upload/page.tsx         new meeting form
    dashboard/page.tsx      DO / DONE task board
    meetings/page.tsx       meeting history
    meetings/[id]/page.tsx  MoM + transcript + that meeting's tasks
  lib/api.ts               typed fetch client
  components/TaskCard.tsx  task card w/ inline reminder-interval editing
```

## Setup

### Prerequisites
- Python 3.11+ (3.13 also works — see note below)
- Node.js 20+
- A free [Supabase](https://supabase.com) account (database) — no credit card required for the free tier
- A free [Google AI Studio API key](https://aistudio.google.com/apikey) (task extraction + MoM) — no credit card required
- A free [Brevo](https://www.brevo.com) account (sends reminder emails via HTTP API — see why below) — no credit card required

> **Note on local Whisper:** transcription runs entirely on your machine via
> `faster-whisper` — no API key, no per-minute cost, and no system `ffmpeg`
> install needed (audio decoding is bundled in). The trade-off is the first
> transcription triggers a one-time model download (tens to a few hundred MB
> depending on `WHISPER_MODEL_SIZE`), and it runs on your CPU. Start with the
> `base` model size and a short test clip.

> **Why Brevo instead of Gmail SMTP:** most free hosting platforms — Render's
> free tier included — block all outbound traffic on SMTP ports 25/465/587
> to stop free accounts being abused for spam. That block happens at the
> network level before your username/password are even checked, so it shows
> up as a connection timeout no matter how correct your Gmail App Password
> is. Brevo's API sends email over a normal HTTPS POST (port 443, never
> blocked), and — unlike Resend or SendGrid — only requires verifying a
> single sender email address rather than a whole custom domain, which
> makes it the practical free option for a project like this.

### 0.5 Set up Brevo (one-time)

1. Go to [brevo.com](https://www.brevo.com) → sign up free (no card)
2. Top-right menu → **SMTP & API** → **API Keys** tab → **Generate a new API key** → copy it (this is `BREVO_API_KEY`)
3. Go to **Senders, Domains & Dedicated IPs** → **Senders** tab → **Add a sender** → enter the email address you want reminders to be sent *from* (can be your own personal email) → Brevo emails you a verification link → click it
4. That verified email is your `BREVO_SENDER_EMAIL`

### 0. Create your Supabase project (one-time)

1. Go to [supabase.com](https://supabase.com) → sign up (free, no card) → **New Project**
2. Pick an organization, name the project (e.g. `ai-meeting-agent`), set a
   database password (save it somewhere — you'll need it in a moment), pick
   a region close to you, and click **Create new project**. Wait ~2 minutes
   for it to provision.
3. Once it's ready, go to **Project Settings** (gear icon) → **Database**.
4. Under **Connection string**, select **URI**, and make sure the toggle is
   set to **Session pooler** (not "Transaction pooler" or "Direct
   connection") — this app is a long-running server (not a serverless
   function), and the session pooler is the right mode for that.
5. Copy the connection string. It looks like:
   ```
   postgresql://postgres.xxxxxxxxxxxx:[YOUR-PASSWORD]@aws-0-region.pooler.supabase.com:5432/postgres
   ```
6. Replace `[YOUR-PASSWORD]` with the database password you set in step 2 —
   this full string is your `DATABASE_URL`.

You don't need to create any tables manually — the app creates them
automatically on first startup (`Base.metadata.create_all()` in
`database.py`). You can watch them appear under **Table Editor** in the
Supabase dashboard after your first run.

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

```bash
cp .env.example .env
# edit .env: add DATABASE_URL (step 0), GOOGLE_API_KEY, BREVO_API_KEY +
# BREVO_SENDER_EMAIL (step 0.5), and CONFIRM_TOKEN_SECRET (generate below)
python -c "import secrets; print(secrets.token_hex(32))"

uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000`. Interactive docs at
`http://localhost:8000/docs`. Check your Supabase dashboard's **Table
Editor** — you should see `meetings` and `tasks` tables appear the moment
the app starts.

The first time you process a meeting via audio/video upload, Whisper will
download its model weights (cached after that) — expect the first request to
take noticeably longer.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # defaults to http://localhost:8000, edit if needed
npm run dev
```

Open `http://localhost:3000`.

### 3. Try it end-to-end

1. Go to **New Meeting** → **Paste transcript** → paste something like:
   ```
   Rahul: Let's finalize the PPT slides by tomorrow evening.
   Priya: Sure, I'll also send the client follow-up email today.
   Amit: I'll review the budget sheet by Friday, it's high priority.
   ```
2. You'll land on the meeting page while it processes (a few seconds), then see
   the generated Minutes of Meeting and extracted tasks.
3. **Important:** the LLM won't invent an email address, so open each task
   and add the assignee's real email (via the dashboard — editing email
   isn't in the UI yet, see note below) before reminders can be sent.
4. Go to **Dashboard** — tasks appear in **DO**. Set a short reminder interval
   (e.g. 1 minute) to see the flow quickly.
5. Within the interval, the scheduler sends the reminder email. Click
   **✅ Yes Completed** in the email — the task moves to **DONE** and stops
   reminding. Click **❌ Still Working** — it stays in DO and reschedules.

> **Note on editing task email/owner from the UI:** the dashboard's `TaskCard`
> currently exposes reminder-interval editing, marking done, and delete inline.
> Owner/email/deadline editing is supported by the backend
> (`PATCH /api/tasks/{id}` accepts `owner`, `email`, `deadline`, `priority`)
> but isn't wired to a form in the UI yet — call the endpoint directly (e.g.
> via `/docs`) or extend `TaskCard.tsx` with an edit-all form as a next step.

### 4. Docker (optional)

```bash
# fill in backend/.env first (see step 1)
docker compose up --build
```

Frontend on `:3000`, backend on `:8000`.

## Key design decisions

- **Supabase Postgres, not SQLite** — the app is stateful across restarts
  (tasks, reminder timestamps, meeting history) and most free hosting
  platforms (Render, Koyeb, etc.) wipe local files on redeploy, so a real
  managed database is required, not a file. Supabase's free tier is
  genuinely free-forever, not a trial. `pool_pre_ping` + `pool_recycle` are
  set in `database.py` specifically because Supabase's pooler can drop idle
  connections — without those settings the scheduler would intermittently
  fail with "SSL connection has been closed unexpectedly" after sitting idle
  between reminder checks. Table creation still uses `Base.metadata.create_all()`
  for MVP simplicity; add Alembic migrations if this grows past a hackathon
  project.
- **Signed tokens, not accounts, for email confirm links** — the "Yes/No"
  buttons need to work with a single click, no login. Tokens are HMAC-signed
  with `CONFIRM_TOKEN_SECRET` and scoped to one task + one decision, expiring
  after 30 days.
- **Background processing for uploads** — transcription + LLM analysis can
  take a while, so `/api/meetings/upload` and `/transcript` return
  immediately with `status: "processing"`; the frontend polls the meeting
  page until it flips to `"ready"` or `"failed"`.
- **Dashboard has exactly two columns** (DO / DONE), per the brief — the
  intermediate states (`PENDING`, `REMINDER_SENT`, `WAITING_FOR_REPLY`) all
  render in DO, shown as a sub-label on the card so you can still see where a
  task is in its reminder lifecycle.

## Extending this MVP

- **Google Meet auto-join**: the cleanest approach is a headless-Chrome bot
  (e.g. Playwright) that joins as a guest, captures the tab's audio via a
  virtual audio device, and streams it to the transcription pipeline you
  already have here — that's a self-contained service you can drop in ahead
  of `/api/meetings/upload`.
- **Speaker diarization**: run `pyannote.audio` locally on the uploaded file
  before/instead of calling Whisper, and merge speaker turns with Whisper's
  timestamps.
- **Calendar/Gmail integration**: use Google OAuth to auto-fill attendee
  emails instead of requiring manual entry.
- **PDF export of Minutes of Meeting**: the MoM is already stored as Markdown
  (`meeting.mom_markdown`) — pipe it through a Markdown-to-PDF tool (e.g.
  WeasyPrint) behind a new `/api/meetings/{id}/mom.pdf` endpoint.
