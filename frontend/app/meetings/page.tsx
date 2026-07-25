"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, MeetingSummary } from "@/lib/api";

const STATUS_STYLE: Record<string, string> = {
  processing: "text-signal-amber",
  ready: "text-signal-green",
  failed: "text-signal-red",
};

export default function MeetingsPage() {
  const [meetings, setMeetings] = useState<MeetingSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listMeetings()
      .then(setMeetings)
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <p className="stamp text-xs text-signal-amber mb-2">Archive</p>
      <h1 className="font-display text-3xl mb-8">Meeting history</h1>

      {error && (
        <p className="mb-6 text-sm text-signal-red border border-signal-red/30 bg-signal-red/5 px-3 py-2 rounded-sm">
          {error}
        </p>
      )}

      {meetings.length === 0 && !error && (
        <p className="text-ink/50 text-sm">No meetings processed yet.</p>
      )}

      <div className="divide-y divide-ink/10 border-t border-b border-ink/10">
        {meetings.map((m) => (
          <Link
            key={m.id}
            href={`/meetings/${m.id}`}
            className="flex items-center justify-between py-4 hover:bg-white/60 px-2 -mx-2 transition-colors"
          >
            <div>
              <p className="font-display text-lg">{m.title}</p>
              <p className="text-xs text-ink/50 stamp mt-1">
                {new Date(m.created_at + "Z").toLocaleString()} · {m.source_type} · {m.task_count} task
                {m.task_count === 1 ? "" : "s"}
              </p>
            </div>
            <span className={`stamp text-xs ${STATUS_STYLE[m.status] || ""}`}>{m.status}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}
