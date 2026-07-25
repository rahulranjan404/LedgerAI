"use client";

import { useState } from "react";
import { Task } from "@/lib/api";

const STATUS_LABEL: Record<string, string> = {
  PENDING: "Pending",
  REMINDER_SENT: "Reminder sent",
  WAITING_FOR_REPLY: "Waiting for reply",
  COMPLETED: "Completed",
};

function timeAgo(iso: string | null): string {
  if (!iso) return "—";
  const diffMs = Date.now() - new Date(iso + "Z").getTime();
  const mins = Math.round(diffMs / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.round(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}

function timeUntil(iso: string | null): string {
  if (!iso) return "—";
  const diffMs = new Date(iso + "Z").getTime() - Date.now();
  if (diffMs <= 0) return "due now";
  const mins = Math.round(diffMs / 60000);
  if (mins < 60) return `in ${mins}m`;
  const hours = Math.round(mins / 60);
  return `in ${hours}h`;
}

export default function TaskCard({
  task,
  onUpdate,
  onDelete,
}: {
  task: Task;
  onUpdate: (id: string, patch: Partial<Task>) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);

  // Local form state, seeded from the task whenever we enter edit mode.
  const [owner, setOwner] = useState(task.owner);
  const [email, setEmail] = useState(task.email || "");
  const [deadline, setDeadline] = useState(task.deadline || "");
  const [priority, setPriority] = useState(task.priority);
  const [interval, setIntervalVal] = useState(task.reminder_interval_minutes);

  const priorityColor =
    task.priority === "High" ? "text-signal-red" : task.priority === "Low" ? "text-ink/40" : "text-signal-amber";

  function openEdit() {
    setOwner(task.owner);
    setEmail(task.email || "");
    setDeadline(task.deadline || "");
    setPriority(task.priority);
    setIntervalVal(task.reminder_interval_minutes);
    setEditing(true);
  }

  async function saveAll() {
    setSaving(true);
    await onUpdate(task.id, {
      owner: owner.trim() || "Unassigned",
      email: email.trim() || null,
      deadline: deadline.trim() || null,
      priority,
      reminder_interval_minutes: interval,
    });
    setSaving(false);
    setEditing(false);
  }

  if (editing) {
    return (
      <div className="bg-white border border-signal-amber/40 rounded-sm p-4 mb-3 shadow-[2px_2px_0_0_rgba(18,20,28,0.06)]">
        <p className="font-display text-base leading-snug mb-3">{task.task}</p>

        <div className="space-y-2 text-xs">
          <div>
            <label className="stamp text-[10px] text-ink/50 block mb-1">Owner</label>
            <input
              value={owner}
              onChange={(e) => setOwner(e.target.value)}
              className="w-full border border-ink/20 px-2 py-1.5 rounded-sm"
              placeholder="Owner name"
            />
          </div>
          <div>
            <label className="stamp text-[10px] text-ink/50 block mb-1">Email (required for reminders)</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border border-ink/20 px-2 py-1.5 rounded-sm"
              placeholder="name@example.com"
            />
          </div>
          <div className="flex gap-2">
            <div className="flex-1">
              <label className="stamp text-[10px] text-ink/50 block mb-1">Deadline</label>
              <input
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="w-full border border-ink/20 px-2 py-1.5 rounded-sm"
                placeholder="Tomorrow / 2026-08-01"
              />
            </div>
            <div className="w-28">
              <label className="stamp text-[10px] text-ink/50 block mb-1">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="w-full border border-ink/20 px-2 py-1.5 rounded-sm bg-white"
              >
                <option>Low</option>
                <option>Medium</option>
                <option>High</option>
              </select>
            </div>
          </div>
          <div>
            <label className="stamp text-[10px] text-ink/50 block mb-1">Ask for update every (minutes)</label>
            <input
              type="number"
              min={1}
              value={interval}
              onChange={(e) => setIntervalVal(Number(e.target.value))}
              className="w-24 border border-ink/20 px-2 py-1.5 rounded-sm"
            />
          </div>
        </div>

        <div className="mt-4 flex gap-3 stamp text-[10px]">
          <button onClick={saveAll} disabled={saving} className="text-signal-green disabled:opacity-50">
            {saving ? "Saving…" : "Save"}
          </button>
          <button onClick={() => setEditing(false)} className="text-ink/40">
            Cancel
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white border border-ink/10 rounded-sm p-4 mb-3 shadow-[2px_2px_0_0_rgba(18,20,28,0.06)]">
      <div className="flex items-start justify-between gap-2">
        <p className="font-display text-base leading-snug">{task.task}</p>
        <span className={`stamp text-[10px] shrink-0 ${priorityColor}`}>{task.priority}</span>
      </div>

      <div className="mt-2 text-sm text-ink/70">
        <span className="font-medium">{task.owner}</span>
        {task.email ? (
          <span className="text-ink/40"> · {task.email}</span>
        ) : (
          <button onClick={openEdit} className="text-signal-red/70 hover:underline">
            {" "}
            · no email on file — add one
          </button>
        )}
      </div>

      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink/50 stamp">
        <span>Deadline: {task.deadline || "—"}</span>
        <span>{STATUS_LABEL[task.status]}</span>
      </div>

      {task.status !== "COMPLETED" && (
        <div className="mt-2 text-xs text-ink/50">
          Last reminder: {timeAgo(task.last_reminder_sent_at)} · Next: {timeUntil(task.next_reminder_at)} ·{" "}
          {task.reminders_sent_count} sent
        </div>
      )}

      <div className="mt-3 flex items-center justify-between">
        <button onClick={openEdit} className="stamp text-[10px] text-ink/50 hover:text-ink">
          Every {task.reminder_interval_minutes}m · Edit
        </button>

        <div className="flex gap-3 stamp text-[10px]">
          {task.status !== "COMPLETED" ? (
            <button
              onClick={() => onUpdate(task.id, { status: "COMPLETED" })}
              className="text-signal-green hover:underline"
            >
              Mark done
            </button>
          ) : (
            <button
              onClick={() => onUpdate(task.id, { status: "PENDING" })}
              className="text-ink/40 hover:underline"
            >
              Reopen
            </button>
          )}
          <button onClick={() => onDelete(task.id)} className="text-signal-red/70 hover:underline">
            Delete
          </button>
        </div>
      </div>
    </div>
  );
}
