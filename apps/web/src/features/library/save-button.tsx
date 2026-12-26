"use client";

import { useRouter } from "next/navigation";
import { useOptimistic, useState, useTransition } from "react";
import { Notice } from "@/components/ui/notice";
import { put } from "@/lib/api";

/** Shows the change at once and puts it back if saving fails. */
export function SaveButton({ id, title, saved }: { id: string; title: string; saved: boolean }) {
  const router = useRouter();
  const [saving, startSaving] = useTransition();
  const [isSaved, setIsSaved] = useOptimistic(saved);
  const [problem, setProblem] = useState<string | null>(null);

  function change() {
    if (saving) return;
    setProblem(null);
    startSaving(async () => {
      setIsSaved(!isSaved);
      const result = await put(`/library/${id}/saved`, { saved: !isSaved });
      if (result.ok) router.refresh();
      else setProblem(result.message);
    });
  }

  return (
    <div className="mt-3 space-y-3">
      <button
        type="button"
        aria-pressed={isSaved}
        onClick={change}
        className={`min-h-11 rounded-full border-2 px-5 text-lg ${
          isSaved ? "border-bright bg-bright font-semibold text-evergreen" : "border-evergreen/50 hover:border-evergreen"
        }`}
      >
        {isSaved && <span aria-hidden="true">✓ </span>}
        {isSaved ? "Saved" : "Save"}
        <span className="sr-only">: {title}</span>
      </button>
      <Notice>{problem}</Notice>
    </div>
  );
}
