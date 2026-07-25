"use client";

import { useEffect, useState, useCallback } from "react";
import { api, Task } from "@/lib/api";
import TaskCard from "@/components/TaskCard";

export default function DashboardPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const data = await api.listTasks();
      setTasks(data);
      setError(null);
    } catch (e: any) {
      setError(e.message || "Could not reach the backend API.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    // Poll every 15s so reminder statuses / email replies show up without a manual refresh.
    const id = setInterval(refresh, 15000);
    return () => clearInterval(id);
  }, [refresh]);

  async function handleUpdate(id: string, patch: Partial<Task>) {
    await api.updateTask(id, patch);
    refresh();
  }

  async function handleDelete(id: string) {
    await api.deleteTask(id);
    refresh();
  }

  const doTasks = tasks.filter((t) => t.status !== "COMPLETED");
  const doneTasks = tasks.filter((t) => t.status === "COMPLETED");

  return (
    <div>
      <p className="stamp text-xs text-signal-amber mb-2">Live ledger</p>
      <h1 className="font-display text-3xl mb-8">Dashboard</h1>

      {error && (
        <p className="mb-6 text-sm text-signal-red border border-signal-red/30 bg-signal-red/5 px-3 py-2 rounded-sm">
          {error} — is the backend running at the configured API URL?
        </p>
      )}

      {!loading && tasks.length === 0 && !error && (
        <p className="text-ink/50 text-sm">
          No tasks yet. Process a meeting from the &quot;New Meeting&quot; page to populate the ledger.
        </p>
      )}

      <div className="grid md:grid-cols-2 gap-8">
        <div>
          <div className="stamp text-xs mb-3 pb-2 border-b-2 border-ink flex justify-between">
            <span>DO</span>
            <span className="text-ink/40">{doTasks.length}</span>
          </div>
          {doTasks.map((t) => (
            <TaskCard key={t.id} task={t} onUpdate={handleUpdate} onDelete={handleDelete} />
          ))}
        </div>
        <div>
          <div className="stamp text-xs mb-3 pb-2 border-b-2 border-signal-green flex justify-between">
            <span>DONE</span>
            <span className="text-ink/40">{doneTasks.length}</span>
          </div>
          {doneTasks.map((t) => (
            <TaskCard key={t.id} task={t} onUpdate={handleUpdate} onDelete={handleDelete} />
          ))}
        </div>
      </div>
    </div>
  );
}
