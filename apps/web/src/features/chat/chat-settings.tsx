"use client";

import { useRouter } from "next/navigation";
import { useId, useState, useTransition, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { put } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import type { ChatHome } from "./chat";

const MOST_NOTES = 10;

/** What the student lets the chat use, and what they ask it to remember. Every change is saved at once. */
export function ChatSettings({ settings, company }: { settings: ChatHome["settings"]; company: string }) {
  const id = useId();
  const router = useRouter();
  const ready = useReady();
  const [saving, begin] = useTransition();
  const busy = saving || !ready;
  const [note, setNote] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const { share_results, notes } = settings;

  const save = (change: Partial<Pick<typeof settings, "share_results" | "notes">>, whenSaved?: () => void) =>
    begin(async () => {
      setProblem(null);
      const result = await put("/chats/settings", { share_results, notes, ...change });
      if (!result.ok) return setProblem(result.message);
      whenSaved?.();
      router.refresh();
    });

  function add(event: FormEvent) {
    event.preventDefault();
    if (note.trim().length >= 2) save({ notes: [...notes, note.trim()] }, () => setNote(""));
  }

  return (
    <div className="mt-6 space-y-8 text-lg">
      <section aria-labelledby={`${id}-results`}>
        <h2 id={`${id}-results`} className="text-xl font-semibold">
          Your practice results
        </h2>
        <label className="mt-2 flex min-h-11 cursor-pointer items-start gap-3">
          <input
            type="checkbox"
            checked={share_results}
            disabled={busy}
            onChange={({ target }) => save({ share_results: target.checked })}
            aria-describedby={`${id}-results-hint`}
            className="mt-1 size-5 shrink-0 accent-ocean"
          />
          Let the chat use my practice results
        </label>
        <p id={`${id}-results-hint`} className="text-evergreen/80">
          It can then explain weak topics more carefully. {company} gets your latest scores, the topics to study again
          and the titles of writing you handed in, but not the writing itself.
        </p>
      </section>

      <section aria-labelledby={`${id}-notes`}>
        <h2 id={`${id}-notes`} className="text-xl font-semibold">
          What the chat should remember
        </h2>
        {notes.length > 0 && (
          <ul className="mt-2 divide-y divide-evergreen/10">
            {notes.map((one) => (
              <li key={one} className="flex items-center gap-4 py-1">
                <span className="min-w-0 flex-1 break-words">{one}</span>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => save({ notes: notes.filter((other) => other !== one) })}
                  className="min-h-11 font-semibold underline underline-offset-4"
                >
                  Remove<span className="sr-only"> “{one}”</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        {notes.length < MOST_NOTES ? (
          <form onSubmit={add} className="mt-2">
            <label htmlFor={`${id}-note`} id={`${id}-note-label`}>
              For example, “Explain maths with cricket”. It is sent with every message, so leave out private details.
            </label>
            <div className="mt-2 flex flex-wrap gap-3">
              <input
                id={`${id}-note`}
                value={note}
                maxLength={200}
                autoComplete="off"
                onChange={(event) => setNote(event.target.value)}
                className="min-h-12 min-w-0 flex-1 basis-56 rounded-lg border-2 border-slate bg-white px-3"
              />
              <Button type="submit" look="quiet" disabled={busy || note.trim().length < 2}>
                Remember
              </Button>
            </div>
          </form>
        ) : (
          <p className="mt-2">The chat can remember {MOST_NOTES} things. Remove one to add another.</p>
        )}
      </section>
      <Notice>{problem}</Notice>
    </div>
  );
}
