import type { Metadata } from "next";
import "./globals.css";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Ledger — AI Meeting & Follow-up Agent",
  description: "From meeting to minutes to a completed task, automatically.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-body min-h-screen">
        <header className="border-b border-ink/10 bg-paper/80 backdrop-blur sticky top-0 z-10">
          <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
            <Link href="/" className="font-display text-xl tracking-tight">
              Ledger <span className="stamp text-[10px] align-top ml-1 text-signal-amber">MVP</span>
            </Link>
            <nav className="flex gap-6 stamp text-xs">
              <Link href="/upload" className="hover:text-signal-amber transition-colors">New Meeting</Link>
              <Link href="/dashboard" className="hover:text-signal-amber transition-colors">Dashboard</Link>
              <Link href="/meetings" className="hover:text-signal-amber transition-colors">History</Link>
            </nav>
          </div>
        </header>
        <main className="max-w-6xl mx-auto px-6 py-10">{children}</main>
      </body>
    </html>
  );
}
