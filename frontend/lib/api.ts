const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export type TaskStatus = "PENDING" | "REMINDER_SENT" | "WAITING_FOR_REPLY" | "COMPLETED";

export interface Task {
  id: string;
  meeting_id: string;
  task: string;
  owner: string;
  email: string | null;
  deadline: string | null;
  priority: string;
  status: TaskStatus;
  reminder_interval_minutes: number;
  last_reminder_sent_at: string | null;
  next_reminder_at: string | null;
  reminders_sent_count: number;
  created_at: string;
  completed_at: string | null;
}

export interface MeetingSummary {
  id: string;
  title: string;
  source_type: string;
  status: string;
  created_at: string;
  task_count: number;
}

export interface Meeting extends MeetingSummary {
  error_message?: string | null;
  summary?: string | null;
  decisions?: string[];
  attendees?: string[];
  next_steps?: string[];
  mom_markdown?: string | null;
  transcript?: string | null;
  tasks: Task[];
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: options?.body instanceof FormData ? undefined : { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return res.json();
}

export const api = {
  listTasks: () => request<Task[]>("/api/tasks"),
  updateTask: (id: string, patch: Partial<Task>) =>
    request<Task>(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify(patch) }),
  deleteTask: (id: string) => request<{ ok: boolean }>(`/api/tasks/${id}`, { method: "DELETE" }),

  listMeetings: () => request<MeetingSummary[]>("/api/meetings"),
  getMeeting: (id: string) => request<Meeting>(`/api/meetings/${id}`),

  submitTranscript: (title: string, transcript: string, meetLink?: string) =>
    request<Meeting>("/api/meetings/transcript", {
      method: "POST",
      body: JSON.stringify({ title, transcript, meet_link: meetLink || null }),
    }),

  uploadRecording: (file: File, title: string, meetLink?: string) => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    if (meetLink) form.append("meet_link", meetLink);
    return request<Meeting>("/api/meetings/upload", { method: "POST", body: form });
  },
};

export { API_BASE };
