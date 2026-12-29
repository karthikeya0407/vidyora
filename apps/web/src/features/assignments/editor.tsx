"use client";

import { useRouter } from "next/navigation";
import { useId, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { create } from "@/lib/api";
import { useAutosave } from "@/lib/use-autosave";
import { useReady } from "@/lib/use-ready";
import { countWords, lengthAdvice, type Draft, type Task, type Written } from "./assignment";

/** Saves by itself while the student writes. Give it a new key when the saved draft changes elsewhere. */
export function Editor({ task, draft }: { task: Task; draft: Draft }) {
  const id = useId();
  const router = useRouter();
  const [text, setText] = useState(draft.text);
  const [checks, setChecks] = useState(draft.checks);
  const ready = useReady();
  const [handingIn, setHandingIn] = useState(false);
  const [notHandedIn, setNotHandedIn] = useState<string | null>(null);
  const latest = useRef<Written>({ text: draft.text, checks: draft.checks });
  const count = countWords(text);
  const path = `/assignments/tasks/${task.id}`;
  const { state, problem, changed, stop } = useAutosave<Written>(`${path}/draft`, change);

  function change(part: Partial<Written>) {
    latest.current = { ...latest.current, ...part };
    setText(latest.current.text);
    setChecks(latest.current.checks);
    changed(latest.current);
  }

  async function handIn() {
    setNotHandedIn(null);
    setHandingIn(true);
    await stop();
    const result = await create<{ id: string }>(`${path}/hand-in`, latest.current);
    setHandingIn(false);
    if (!result.ok) return setNotHandedIn(result.message);
    // Next.js can keep this page hidden and show it again, so it must be empty for the next try.
    latest.current = { text: "", checks: [] };
    setText("");
    setChecks([]);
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
        <Notice>{notHandedIn ?? problem}</Notice>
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
