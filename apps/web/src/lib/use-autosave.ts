import { useEffect, useRef, useState } from "react";
import { put } from "./api";
import { hold, takeBack } from "./unsaved";

const PAUSE = 1000; // milliseconds without typing before we save
const SMALL = 60_000; // bytes a browser agrees to finish sending after the page is closed

/**
 * Saves by itself while the student writes, and at once when they leave. The path must not change.
 * "restore" receives words that were typed just before a reload, and must put them on the page and
 * call "changed".
 */
export function useAutosave<T extends object>(path: string, restore: (held: T) => void) {
  const [state, setState] = useState<"" | "Saving" | "Saved" | "Not saved">("");
  const [problem, setProblem] = useState<string | null>(null);
  const waiting = useRef<T | null>(null);
  const newest = useRef<T | null>(null);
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
      const result = await put(path, now, { evenIfClosed });
      if (newest.current !== now) return;
      if (result.ok) newest.current = null;
      setState(result.ok ? "Saved" : "Not saved");
      setProblem(result.ok ? null : result.message);
    });
  }

  const saveNow = useRef(save);
  const restoreNow = useRef(restore);
  useEffect(() => {
    saveNow.current = save;
    restoreNow.current = restore;
  });
  useEffect(() => {
    const held = takeBack<T>(path);
    if (held) restoreNow.current(held);
  }, [path]);
  useEffect(() => {
    const flush = () => saveNow.current();
    const leave = () => {
      if (newest.current) hold(path, newest.current);
      flush();
    };
    // On a refresh, "pagehide" comes after the browser asked for the page again, so the new page would
    // show the older words. Phones often skip "beforeunload", so both are needed.
    window.addEventListener("beforeunload", leave);
    window.addEventListener("pagehide", leave);
    return () => {
      window.removeEventListener("beforeunload", leave);
      window.removeEventListener("pagehide", leave);
      flush();
    };
  }, [path]);

  return {
    state,
    problem,
    changed(now: T) {
      waiting.current = newest.current = now;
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
