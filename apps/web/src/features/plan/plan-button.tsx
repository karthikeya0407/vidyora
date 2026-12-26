"use client";

import type { ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post, put } from "@/lib/api";
import { goToTitle, useChange } from "./use-change";

type Choice = { label: ReactNode; days?: number | null; look?: "primary" | "quiet" };

/** Buttons that change the whole plan. With "days" they start or end a break, otherwise they start studying. */
export function PlanButtons({ choices }: { choices: Choice[] }) {
  const { busy, problem, change } = useChange();

  const press = (days?: number | null) =>
    change(() => (days === undefined ? post("/plan/start") : put("/plan/break", { days })), goToTitle);

  return (
    <div className="mt-5 space-y-3">
      <div className="flex flex-wrap gap-3">
        {choices.map(({ label, days, look }, place) => (
          <Button key={place} look={look} disabled={busy} onClick={() => press(days)}>
            {label}
          </Button>
        ))}
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
