"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { create, put } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import { countWords, lengthAdvice, type Draft, type Task, type Written } from "./assignment";

const PAUSE = 1000; // milliseconds without typing before we save

/** Saves by itself while the student writes. Give it a new key when the saved draft changes elsewhere. */
export function Editor({ task, draft }: { task: Task; draft: Draft }) {
  const id = useId();
  const router = useRouter();
  const [text, setText] = useState(draft.text);
  const [checks, setChecks] = useState(draft.checks);
  const [state, setState] = useState<"" | "Saving" | "Saved" | "Not saved">("");
  const ready = useReady();
  const [handingIn, setHandingIn] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const latest = useRef<Written>({ text: draft.text, checks: draft.checks });
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  // Saves happen one after another, so the newest words are always the ones that stay.
  const saving = useRef<Promise<unknown>>(Promise.resolve());
  const count = countWords(text);
  const path = `/assignments/tasks/${task.id}`;

  function save() {
    clearTimeout(timer.current);
    timer.current = undefined;
    const now = latest.current;
    saving.current = saving.current.then(async () => {
      const result = await put(`${path}/draft`, now, { evenIfClosed: true });
      if (latest.current !== now) return;
      setState(result.ok ? "Saved" : "Not saved");
      setProblem(result.ok ? null : result.message);
    });
  }

  function change(part: Partial<Written>) {
    latest.current = { ...latest.current, ...part };
    setText(latest.current.text);
    setChecks(latest.current.checks);
    setState("Saving");
    clearTimeout(timer.current);
    timer.current = setTimeout(save, PAUSE);
  }

  const saveNow = useRef(save);
  useEffect(() => {
    saveNow.current = save;
  });
  useEffect(() => {
    const flush = () => {
      if (timer.current !== undefined) saveNow.current();
    };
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

  async function handIn() {
    clearTimeout(timer.current);
    timer.current = undefined;
    setProblem(null);
    setHandingIn(true);
    await saving.current;
    const result = await create<{ id: string }>(`${path}/hand-in`, latest.current);
    setHandingIn(false);
    if (!result.ok) return setProblem(result.message);
    // Next.js can keep this page hidden and show it again, so it must be empty for the next try.
    latest.current = { text: "", checks: [] };
    setText("");
    setChecks([]);
    setState("");
    router.push(`/practice/assignments/writings/${result.made.id}`);
  }

  return (
    <section aria-labelledby={`${id}-title`} className="panel p-5 text-lg sm:p-6">
      <h2 id={`${id}-title`} className="text-xl font-semibold">
        <label htmlFor={`${id}-text`}>Your answer</label>
      </h2>
      <textarea
        id={`${id}-text`}
        rows={14}
        maxLength={8000}
        value={text}
        disabled={handingIn || !ready}
        spellCheck={false}
        aria-describedby={`${id}-count`}
        onChange={(event) => change({ text: event.target.value })}
        className="mt-3 w-full rounded-lg border-2 border-slate bg-white p-3 leading-relaxed"
      />
      <div className="mt-1 flex flex-wrap justify-between gap-x-6">
        <p id={`${id}-count`}>
          <strong className="font-semibold">
            {count} {count === 1 ? "word" : "words"}.
          </strong>{" "}
          {lengthAdvice(count, task.words)}
        </p>
        <p role="status" className="text-evergreen/75">
          {state}
        </p>
      </div>

      <fieldset disabled={handingIn || !ready} className="mt-6">
        <legend className="text-xl font-semibold">Check it yourself first</legend>
        <p className="mt-1 text-evergreen/85">Read your answer again, and tick what is true.</p>
        <div className="mt-3 space-y-1">
          {task.checks.map((check) => (
            <label
              key={check}
              className="flex min-h-11 cursor-pointer items-start gap-3 rounded-lg px-2 py-2 hover:bg-mist"
            >
              <input
                type="checkbox"
                checked={checks.includes(check)}
                onChange={({ target }) =>
                  change({
                    checks: target.checked
                      ? [...latest.current.checks, check]
                      : latest.current.checks.filter((one) => one !== check),
                  })
                }
                className="mt-1 size-5 shrink-0 accent-ocean"
              />
              {check}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="mt-6 space-y-4">
        <Notice>{problem}</Notice>
        <Button onClick={() => void handIn()} disabled={handingIn || !ready || count === 0}>
          {handingIn ? "Handing in" : "Hand in"}
        </Button>
        <p className="text-evergreen/75">
          After you hand it in, this version can’t change. You can write a better one.
        </p>
      </div>
    </section>
  );
}
