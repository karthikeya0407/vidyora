"use client";

import { useState } from "react";

const WORDS = { ready: "Copy", copied: "Copied", failed: "Could not copy" };

export function CopyButton({ text }: { text: string }) {
  const [state, setState] = useState<keyof typeof WORDS>("ready");
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
    } catch {
      setState("failed");
    }
    setTimeout(() => setState("ready"), 2000);
  }
  return (
    <button
      type="button"
      onClick={() => void copy()}
      className="-ml-3 min-h-11 rounded-lg px-3 font-semibold text-ocean hover:bg-mist"
    >
      <span aria-live="polite">{WORDS[state]}</span>
    </button>
  );
}
