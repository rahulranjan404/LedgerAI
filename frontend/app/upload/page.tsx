"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

type Mode = "transcript" | "recording";

export default function UploadPage() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("transcript");
  const [title, setTitle] = useState("");
  const [transcript, setTranscript] = useState("");
  const [meetLink, setMeetLink] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const meetingTitle = title || "Untitled Meeting";
      let meeting;
      if (mode === "transcript") {
        if (!transcript.trim()) throw new Error("Paste a transcript first.");
        meeting = await api.submitTranscript(meetingTitle, transcript, meetLink);
      } else {
        if (!file) throw new Error("Choose an audio or video file first.");
        meeting = await api.uploadRecording(file, meetingTitle, meetLink);
      }
      router.push(`/meetings/${meeting.id}`);
    } catch (err: any) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-xl">
      <p className="stamp text-xs text-signal-amber mb-2">New meeting</p>
      <h1 className="font-display text-3xl mb-8">Bring a meeting in</h1>

      <div className="flex gap-2 mb-6 stamp text-xs">
        <button
          onClick={() => setMode("transcript")}
          className={`px-4 py-2 border ${mode === "transcript" ? "bg-ink text-paper border-ink" : "border-ink/20"}`}
        >
          Paste transcript
        </button>
        <button
          onClick={() => setMode("recording")}
          className={`px-4 py-2 border ${mode === "recording" ? "bg-ink text-paper border-ink" : "border-ink/20"}`}
        >
          Upload recording
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        <div>
          <label className="stamp text-xs block mb-1">Meeting title</label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Weekly Product Sync"
            className="w-full border border-ink/20 bg-white px-3 py-2 rounded-sm focus:outline-none focus:ring-2 focus:ring-signal-amber"
          />
        </div>

        <div>
          <label className="stamp text-xs block mb-1">Google Meet link (optional, for reference)</label>
          <input
            value={meetLink}
            onChange={(e) => setMeetLink(e.target.value)}
            placeholder="https://meet.google.com/..."
            className="w-full border border-ink/20 bg-white px-3 py-2 rounded-sm focus:outline-none focus:ring-2 focus:ring-signal-amber"
          />
          <p className="text-xs text-ink/50 mt-1">
            Auto-joining a live meeting isn&apos;t implemented in this MVP — paste the transcript
            or upload the recording once it&apos;s available.
          </p>
        </div>

        {mode === "transcript" ? (
          <div>
            <label className="stamp text-xs block mb-1">Transcript</label>
            <textarea
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              rows={10}
              placeholder="Rahul: Let's finalize the PPT by tomorrow...&#10;Priya: I'll handle the client email..."
              className="w-full border border-ink/20 bg-white px-3 py-2 rounded-sm font-mono text-sm focus:outline-none focus:ring-2 focus:ring-signal-amber"
            />
            <p className="text-xs text-ink/50 mt-1">Works with English, Hindi, or mixed Hinglish text.</p>
          </div>
        ) : (
          <div>
            <label className="stamp text-xs block mb-1">Audio or video file</label>
            <input
              type="file"
              accept="audio/*,video/*"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full border border-ink/20 bg-white px-3 py-2 rounded-sm"
            />
            <p className="text-xs text-ink/50 mt-1">
              Transcribed with Whisper — English, Hindi, and Hinglish speech are all supported.
            </p>
          </div>
        )}

        {error && (
          <p className="text-sm text-signal-red border border-signal-red/30 bg-signal-red/5 px-3 py-2 rounded-sm">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="bg-ink text-paper px-5 py-3 rounded-sm stamp text-xs hover:bg-signal-amber transition-colors disabled:opacity-50"
        >
          {loading ? "Processing…" : "Process meeting"}
        </button>
      </form>
    </div>
  );
}
