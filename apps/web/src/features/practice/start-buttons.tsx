"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { create } from "@/lib/api";

export function StartButtons({ subject, name, minutes }: { subject: string; name: string; minutes: number }) {
  const router = useRouter();
  const [starting, begin] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  function start(timed: boolean) {
    setProblem(null);
    begin(async () => {
      const result = await create<{ id: string }>("/practice/tests", { subject, timed });
      if (!result.ok) return setProblem(result.message);
      router.push(`/practice/${result.made.id}`);
    });
  }

  return (
    <div className="mt-6 space-y-3">
      <div className="flex flex-wrap gap-3">
        <Button disabled={starting} onClick={() => start(true)}>
          <span className="sr-only">{name}: </span>Start, {minutes} minutes
        </Button>
        <Button look="quiet" disabled={starting} onClick={() => start(false)}>
          <span className="sr-only">{name}: </span>No clock
        </Button>
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
