import { useEffect, useRef, useState } from "react";
import { put } from "@/lib/api";
import type { Resume } from "./resume";

const PAUSE = 1000; // milliseconds without typing before we save
const SMALL = 60_000; // bytes a browser agrees to finish sending after the page is closed

/** Saves by itself while the student writes, and at once when they leave. */
export function useAutosave() {
  const [state, setState] = useState<"" | "Saving" | "Saved" | "Not saved">("");
  const [problem, setProblem] = useState<string | null>(null);
  const waiting = useRef<Resume | null>(null);
  const newest = useRef<Resume | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  // Saves happen one after another, so the newest words are always the ones that stay.
  const saving = useRef<Promise<unknown>>(Promise.resolve());

  function save() {
    clearTimeout(timer.current);
    const now = waiting.current;
    waiting.current = null;
    if (!now) return;
    saving.current = saving.current.then(async () => {
      const evenIfClosed = new Blob([JSON.stringify(now)]).size < SMALL;
      const result = await put("/resume", now, { evenIfClosed });
      if (newest.current !== now) return;
      setState(result.ok ? "Saved" : "Not saved");
      setProblem(result.ok ? null : result.message);
    });
  }

  const saveNow = useRef(save);
  useEffect(() => {
    saveNow.current = save;
  });
  useEffect(() => {
    const flush = () => saveNow.current();
    // On a refresh, "pagehide" comes after the browser asked for the page again, so the new page would
    // show the older words. Phones often skip "beforeunload", so both are needed.
    window.addEventListener("beforeunload", flush);
    window.addEventListener("pagehide", flush);
    return () => {
      window.removeEventListener("beforeunload", flush);
      window.removeEventListener("pagehide", flush);
      flush();
    };
  }, []);

  return {
    state,
    problem,
    changed(resume: Resume) {
      waiting.current = newest.current = resume;
      setState("Saving");
      clearTimeout(timer.current);
      timer.current = setTimeout(() => saveNow.current(), PAUSE);
    },
    /** Forgets what was not saved yet, and waits for a save that already started. */
    async stop() {
      clearTimeout(timer.current);
      waiting.current = newest.current = null;
      setState("");
      setProblem(null);
      await saving.current;
    },
  };
}
