"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post, put, type ApiResult } from "@/lib/api";
import { clock, type PracticeTest } from "./practice";

/** Closes this part of an exam, or the whole short test. */
const close = ({ id, parts, part }: PracticeTest) =>
  parts.length ? post(`/practice/tests/${id}/next`, { part }) : post(`/practice/tests/${id}/finish`);

/**
 * Saves each answer at once, so closing the page loses nothing.
 * Give it a new key for each part of an exam, so that every part starts fresh.
 */
export function RunningTest({ test }: { test: PracticeTest }) {
  const router = useRouter();
  const [chosen, setChosen] = useState(() => new Map(test.questions.map(({ id, chosen }) => [id, chosen])));
  const [left, setLeft] = useState(test.seconds_left);
  const [asking, setAsking] = useState(false);
  const [finishing, setFinishing] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const endsAt = useRef<number | null>(null);
  // Saves happen one after another, so the last choice is always the one that stays.
  const saving = useRef<Promise<unknown>>(Promise.resolve());
  const empty = test.questions.filter(({ id }) => chosen.get(id) == null).length;
  const timeIsUp = left === 0;
  const heading = useRef<HTMLHeadingElement>(null);
  const list = useRef<HTMLOListElement>(null);
  const { parts, part } = test;
  const goesOn = part + 1 < parts.length;
  const action = goesOn ? "Next part" : "Finish";

  function choose(question: string, choice: number | null) {
    const before = chosen.get(question) ?? null;
    setProblem(null);
    setAsking(false);
    setChosen((now) => new Map(now).set(question, choice));
    saving.current = saving.current.then(async () => {
      const result = await put(`/practice/tests/${test.id}/answer`, { question, choice });
      if (result.ok) return;
      setProblem(result.message);
      setChosen((now) => (now.get(question) === choice ? new Map(now).set(question, before) : now));
    });
  }

  function show(result: ApiResult) {
    if (result.ok) return router.refresh();
    setFinishing(false);
    setProblem(result.message);
  }

  async function finish() {
    setProblem(null);
    setFinishing(true);
    await saving.current;
    show(await close(test));
  }

  function keepGoing() {
    setAsking(false);
    const first = test.questions.find(({ id }) => chosen.get(id) == null);
    list.current?.querySelector<HTMLInputElement>(`input[name="${first?.id}"]`)?.focus();
  }

  useEffect(() => {
    // The first part opens like any other page. Later parts replace the one before.
    if (part > 0) heading.current?.focus();
  }, [part]);

  useEffect(() => {
    if (test.seconds_left === null) return;
    // The end is a fixed moment, because browsers slow down the timers of hidden pages.
    endsAt.current ??= Date.now() + test.seconds_left * 1000;
    const end = endsAt.current;
    const timer = setInterval(() => {
      const seconds = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      setLeft(seconds);
      if (seconds === 0) clearInterval(timer);
    }, 500);
    return () => clearInterval(timer);
  }, [test.seconds_left]);

  useEffect(() => {
    if (!timeIsUp) return;
    let current = true;
    void saving.current
      .then(() => close(test))
      .then((result) => {
        if (!current) return;
        if (result.ok) router.refresh();
        else setProblem(result.message);
      });
    return () => {
      current = false;
    };
  }, [timeIsUp, test, router]);

  return (
    <>
      {parts.length > 0 && (
        <h2 ref={heading} tabIndex={-1} className="mt-3 scroll-mt-28 text-2xl font-semibold outline-none">
          Part {part + 1} of {parts.length}: {parts[part].name}
        </h2>
      )}
      <div className="panel sticky top-2 z-10 mt-6 flex flex-wrap items-center gap-x-6 gap-y-2 px-5 py-3 text-lg lg:top-4">
        {left !== null && (
          <p>
            <span className="text-evergreen/75">Time left</span>{" "}
            <span role="timer" className="text-xl font-semibold tabular-nums">
              {clock(left)}
            </span>
          </p>
        )}
        <p>
          {test.questions.length - empty} of {test.questions.length} answered
        </p>
        <p role="status" className="font-semibold empty:hidden">
          {timeIsUp ? "Time is up" : left !== null && left <= 60 && "One minute left"}
        </p>
        <Button
          className="ml-auto"
          disabled={finishing}
          onClick={() => (empty > 0 && !timeIsUp ? setAsking(true) : void finish())}
        >
          {finishing ? "One moment" : action}
        </Button>
        {asking && !finishing && (
          <div role="alert" className="flex w-full flex-wrap items-center gap-4 border-t border-evergreen/10 pt-3">
            <p className="font-semibold">
              {empty} {empty === 1 ? "question has" : "questions have"} no answer.
              {goesOn && " You can’t come back to this part."}
            </p>
            <Button look="quiet" onClick={() => void finish()}>
              {action} anyway
            </Button>
            <Button look="quiet" onClick={keepGoing}>
              Keep going
            </Button>
          </div>
        )}
        <div className="w-full empty:hidden">{problem && <Notice>{problem}</Notice>}</div>
      </div>

      <ol ref={list} className="mt-4 space-y-4">
        {test.questions.map(({ id, passage, question, options }, index) => (
          <li key={id} className="panel p-5 sm:p-6">
            {passage && (
              <p id={`${id}-text`} className="mb-4 max-w-prose rounded-lg bg-mist px-4 py-3 text-lg">
                {passage}
              </p>
            )}
            <fieldset aria-describedby={passage ? `${id}-text` : undefined} disabled={timeIsUp || finishing}>
              <legend className="text-xl font-semibold">
                {index + 1}. {question}
              </legend>
              <div className="mt-4 grid gap-2 sm:grid-cols-2">
                {options.map((option, place) => (
                  <label
                    key={option}
                    className="flex min-h-12 cursor-pointer items-center gap-3 rounded-lg border border-slate/40 px-4 py-2 text-lg hover:border-ocean has-checked:border-ocean has-checked:bg-mist has-checked:font-semibold"
                  >
                    <input
                      type="radio"
                      name={id}
                      checked={chosen.get(id) === place}
                      onChange={() => choose(id, place)}
                      className="size-5 shrink-0 scroll-mt-44 accent-ocean"
                    />
                    {option}
                  </label>
                ))}
              </div>
              {chosen.get(id) != null && (
                <button
                  type="button"
                  onClick={() => choose(id, null)}
                  className="mt-3 min-h-11 text-lg underline underline-offset-4"
                >
                  Clear my answer<span className="sr-only"> to question {index + 1}</span>
                </button>
              )}
            </fieldset>
          </li>
        ))}
      </ol>
    </>
  );
}
