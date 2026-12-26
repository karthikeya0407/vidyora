"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import type { ApiResult } from "@/lib/api";

/** Saves a change and shows the new plan. */
export function useChange() {
  const router = useRouter();
  const [busy, begin] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  function change(save: () => Promise<ApiResult>, after?: () => void) {
    if (busy) return;
    setProblem(null);
    begin(async () => {
      const result = await save();
      if (!result.ok) return setProblem(result.message);
      router.refresh();
      after?.();
    });
  }
  return { busy, problem, change };
}

/** For buttons that are about to disappear: the keyboard needs a new place. */
export const goToTitle = () => document.getElementById("plan-title")?.focus();
