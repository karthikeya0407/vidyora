"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useOptimistic, useState, useTransition } from "react";
import { Notice } from "@/components/ui/notice";
import { post, put, type ApiResult } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import { duration, type PlanTask } from "./plan";

/** Shows a tick at once and puts it back if saving fails. */
export function TaskRow({ task, nextDay }: { task: PlanTask; nextDay: string }) {
  const { id, title, detail, link, minutes, moved } = task;
  const router = useRouter();
  const ready = useReady();
  const [saving, startSaving] = useTransition();
  const [done, setDone] = useOptimistic(task.done);
  const [problem, setProblem] = useState<string | null>(null);
  const outside = link.startsWith("https://");

  function change(save: () => Promise<ApiResult>, after?: () => void) {
    if (saving) return;
    setProblem(null);
    startSaving(async () => {
      const result = await save();
      if (!result.ok) return setProblem(result.message);
      router.refresh();
      after?.();
    });
  }

  const tick = () =>
    change(() => {
      setDone(!done);
      return put(`/plan/tasks/${id}`, { done: !done });
    });
  // This row is about to disappear, so the keyboard needs a new place.
  const move = () =>
    change(
      () => post(`/plan/tasks/${id}/move`),
      () => document.getElementById("plan-title")?.focus(),
    );

  return (
    <li className="px-5 py-4 text-lg sm:px-6">
      <div className="flex items-start gap-4">
        <label className="-m-2.5 grid size-12 shrink-0 cursor-pointer place-items-center">
          <input
            type="checkbox"
            checked={done}
            disabled={!ready}
            onChange={tick}
            aria-label={`Done: ${title}`}
            className="size-6 accent-ocean"
          />
        </label>
        <div className="flex min-w-0 grow flex-wrap items-start gap-x-6 gap-y-2">
          <div className="min-w-0 flex-1 basis-72">
            <Link
              href={link}
              {...(outside && { target: "_blank", rel: "noreferrer" })}
              className={`font-semibold break-words underline underline-offset-4 ${done ? "text-evergreen/75" : ""}`}
            >
              {title}
              {outside && <span className="sr-only"> (opens in a new tab)</span>}
            </Link>
            <p className="mt-1 text-evergreen/75">
              {moved && "You moved this here. "}
              {detail}
            </p>
          </div>
          <p className="flex flex-wrap items-center gap-x-4">
            <span className="font-semibold">{duration(minutes)}</span>
            {!done && (
              <button
                type="button"
                aria-disabled={saving}
                onClick={move}
                className="min-h-11 rounded-lg px-3 -my-2 font-semibold text-ocean hover:bg-mist"
              >
                Move to {nextDay}
                <span className="sr-only">: {title}</span>
              </button>
            )}
          </p>
        </div>
      </div>
      <Notice>{problem}</Notice>
    </li>
  );
}
