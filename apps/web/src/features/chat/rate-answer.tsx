"use client";

import { useState } from "react";
import { put } from "@/lib/api";

/** Pressing the chosen button again takes the rating back. */
export function RateAnswer({ id, saved }: { id: string; saved: boolean | null }) {
  const [helpful, setHelpful] = useState(saved);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function rate(value: boolean) {
    const next = helpful === value ? null : value;
    setBusy(true);
    const result = await put(`/chats/turns/${id}/rating`, { helpful: next });
    setBusy(false);
    setFailed(!result.ok);
    if (result.ok) setHelpful(next);
  }

  return (
    <>
      {([true, false] as const).map((value) => (
        <button
          key={String(value)}
          type="button"
          aria-pressed={helpful === value}
          aria-disabled={busy}
          onClick={() => !busy && void rate(value)}
          className="min-h-11 rounded-lg px-3 font-semibold text-ocean hover:bg-mist aria-pressed:bg-ocean aria-pressed:text-white"
        >
          {value ? "Helpful" : "Not helpful"}
        </button>
      ))}
      <span role="status" className="font-semibold empty:hidden">
        {failed && "Your rating was not saved."}
      </span>
    </>
  );
}
