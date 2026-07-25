import Link from "next/link";

const steps = [
  {
    mark: "I",
    title: "Bring the meeting in",
    body: "Paste a transcript, or upload the audio/video recording. A live Google Meet link can be logged too, but auto-join isn't wired up in this MVP — see the README.",
  },
  {
    mark: "II",
    title: "Let the agent read it",
    body: "Whisper transcribes (English, Hindi, and Hinglish all work), then Claude extracts the summary, decisions, and action items into a clean JSON record.",
  },
  {
    mark: "III",
    title: "Work the ledger",
    body: "Every action item lands on your dashboard with an owner, a deadline, and a reminder interval you control — two columns, DO and DONE, nothing else to manage.",
  },
  {
    mark: "IV",
    title: "It follows up so you don't have to",
    body: "On schedule, the assignee gets an email asking if it's done. One click moves the card to DONE and silences the reminder — for good.",
  },
];

export default function LandingPage() {
  return (
    <div>
      <section className="mb-16">
        <p className="stamp text-xs text-signal-amber mb-3">Meeting → Minutes → Done</p>
        <h1 className="font-display text-4xl md:text-5xl leading-tight max-w-2xl">
          The meeting ends. The follow-up doesn&apos;t need you.
        </h1>
        <p className="mt-5 max-w-xl text-ink/70 leading-relaxed">
          Ledger turns a recording or transcript into Minutes of Meeting, pulls out
          who owes what, and chases them by email until it&apos;s actually done —
          then closes the loop itself.
        </p>
        <div className="mt-8 flex gap-4">
          <Link
            href="/upload"
            className="bg-ink text-paper px-5 py-3 rounded-sm stamp text-xs hover:bg-signal-amber transition-colors"
          >
            Start a new meeting
          </Link>
          <Link
            href="/dashboard"
            className="border border-ink/20 px-5 py-3 rounded-sm stamp text-xs hover:border-ink transition-colors"
          >
            View dashboard
          </Link>
        </div>
      </section>

      <section className="grid md:grid-cols-2 gap-px bg-ink/10 border border-ink/10">
        {steps.map((s) => (
          <div key={s.mark} className="bg-paper p-7">
            <div className="flex items-baseline gap-3 mb-2">
              <span className="font-display text-2xl text-signal-amber">{s.mark}</span>
              <h3 className="font-display text-lg">{s.title}</h3>
            </div>
            <p className="text-sm text-ink/70 leading-relaxed">{s.body}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
