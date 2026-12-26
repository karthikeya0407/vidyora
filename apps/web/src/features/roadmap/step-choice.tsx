"use client";

import { useRouter } from "next/navigation";
import { useOptimistic, useState, useTransition } from "react";
import { Notice } from "@/components/ui/notice";
import { put } from "@/lib/api";
import type { StepStatus } from "./roadmap";

const CHOICES: { value: StepStatus; label: string }[] = [
  { value: "done", label: "Done" },
  { value: "not_for_me", label: "Not for me" },
];

/** Shows the choice at once and puts it back if saving fails. Pressing it again clears it. */
export function StepChoice({ slug, step, heading, saved }: { slug: string; step: string; heading: string; saved: StepStatus | null }) {
  const router = useRouter();
  const [saving, startSaving] = useTransition();
  const [status, setStatus] = useOptimistic(saved);
  const [problem, setProblem] = useState<string | null>(null);

  function choose(value: StepStatus) {
    if (saving) return;
    const wanted = status === value ? null : value;
    setProblem(null);
    startSaving(async () => {
      setStatus(wanted);
      const result = await put(`/roadmap/${slug}/steps/${step}`, { status: wanted });
      if (result.ok) router.refresh();
      else setProblem(result.message);
    });
  }

  return (
    <div className="mt-4 space-y-3">
      <div role="group" aria-label={`Your progress: ${heading}`} className="flex flex-wrap gap-3">
        {CHOICES.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            aria-pressed={status === value}
            onClick={() => choose(value)}
            className={`min-h-11 rounded-full border-2 px-5 text-lg ${
              status === value ? "border-bright bg-bright font-semibold text-evergreen" : "border-evergreen/50 hover:border-evergreen"
            }`}
          >
            {status === value && <span aria-hidden="true">✓ </span>}
            {label}
          </button>
        ))}
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
