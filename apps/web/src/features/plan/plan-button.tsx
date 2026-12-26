"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post, put } from "@/lib/api";

type Choice = { label: ReactNode; days?: number | null; look?: "primary" | "quiet" };

/** Buttons that change the whole plan. With "days" they start or end a break, otherwise they start studying. */
export function PlanButtons({ choices }: { choices: Choice[] }) {
  const router = useRouter();
  const [busy, begin] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  function change(days?: number | null) {
    setProblem(null);
    begin(async () => {
      const result = await (days === undefined ? post("/plan/start") : put("/plan/break", { days }));
      if (!result.ok) return setProblem(result.message);
      router.refresh();
      // The pressed button is about to disappear, so the keyboard needs a new place.
      document.getElementById("plan-title")?.focus();
    });
  }

  return (
    <div className="mt-5 space-y-3">
      <div className="flex flex-wrap gap-3">
        {choices.map(({ label, days, look }, place) => (
          <Button key={place} look={look} disabled={busy} onClick={() => change(days)}>
            {label}
          </Button>
        ))}
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
