"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams } from "next/navigation";
import { api, Meeting, Task } from "@/lib/api";
import TaskCard from "@/components/TaskCard";

export default function MeetingDetailPage() {
  const params = useParams<{ id: string }>();
  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showTranscript, setShowTranscript] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const data = await api.getMeeting(params.id);
      setMeeting(data);
      setError(null);
    } catch (e: any) {
      setError(e.message);
    }
  }, [params.id]);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, [refresh]);

  async function handleUpdate(taskId: string, patch: Partial<Task>) {
    await api.updateTask(taskId, patch);
    refresh();
  }
  async function handleDelete(taskId: string) {
    await api.deleteTask(taskId);
    refresh();
  }

  if (error) {
    return <p className="text-signal-red">{error}</p>;
  }
  if (!meeting) {
    return <p className="text-ink/50">Loading…</p>;
  }

  if (meeting.status === "processing") {
    return (
      <div>
        <h1 className="font-display text-3xl mb-4">{meeting.title}</h1>
        <p className="stamp text-xs text-signal-amber animate-pulse">
          Transcribing &amp; analyzing… this page refreshes automatically.
        </p>
      </div>
    );
  }

  if (meeting.status === "failed") {
    return (
      <div>
        <h1 className="font-display text-3xl mb-4">{meeting.title}</h1>
        <p className="text-sm text-signal-red border border-signal-red/30 bg-signal-red/5 px-3 py-2 rounded-sm">
          Processing failed: {meeting.error_message}
        </p>
      </div>
    );
  }

  return (
    <div>
      <p className="stamp text-xs text-signal-amber mb-2">Minutes of Meeting</p>
      <h1 className="font-display text-3xl mb-6">{meeting.title}</h1>

      <section className="mb-8">
        <h2 className="stamp text-xs mb-2 border-b border-ink/10 pb-2">Summary</h2>
        <p className="text-sm leading-relaxed text-ink/80">{meeting.summary || "—"}</p>
      </section>

      <div className="grid md:grid-cols-2 gap-8 mb-10">
        <section>
          <h2 className="stamp text-xs mb-2 border-b border-ink/10 pb-2">Attendees</h2>
          <ul className="text-sm text-ink/80 space-y-1">
            {(meeting.attendees || []).length ? meeting.attendees!.map((a) => <li key={a}>{a}</li>) : <li>—</li>}
          </ul>
        </section>
        <section>
          <h2 className="stamp text-xs mb-2 border-b border-ink/10 pb-2">Decisions</h2>
          <ul className="text-sm text-ink/80 space-y-1 list-disc list-inside">
            {(meeting.decisions || []).length ? meeting.decisions!.map((d) => <li key={d}>{d}</li>) : <li>—</li>}
          </ul>
        </section>
      </div>

      <section className="mb-10">
        <h2 className="stamp text-xs mb-2 border-b border-ink/10 pb-2">Next Steps</h2>
        <ul className="text-sm text-ink/80 space-y-1 list-disc list-inside">
          {(meeting.next_steps || []).length ? meeting.next_steps!.map((n) => <li key={n}>{n}</li>) : <li>—</li>}
        </ul>
      </section>

      <section className="mb-10">
        <h2 className="stamp text-xs mb-3 border-b border-ink/10 pb-2">Action Items ({meeting.tasks.length})</h2>
        {meeting.tasks.length === 0 && <p className="text-sm text-ink/50">No action items were extracted.</p>}
        <div className="grid md:grid-cols-2 gap-4">
          {meeting.tasks.map((t) => (
            <TaskCard key={t.id} task={t} onUpdate={handleUpdate} onDelete={handleDelete} />
          ))}
        </div>
      </section>

      <section>
        <button
          onClick={() => setShowTranscript((s) => !s)}
          className="stamp text-xs text-ink/50 hover:text-ink mb-2"
        >
          {showTranscript ? "Hide" : "Show"} raw transcript
        </button>
        {showTranscript && (
          <pre className="whitespace-pre-wrap text-xs bg-white border border-ink/10 p-4 rounded-sm max-h-96 overflow-y-auto font-mono">
            {meeting.transcript}
          </pre>
        )}
      </section>
    </div>
  );
}
