"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, buttonStyle } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";

export function GoalButton({ slug, title, currentGoal }: { slug: string; title: string; currentGoal: string | null }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const isGoal = currentGoal?.toLowerCase() === title.toLowerCase();

  async function choose() {
    setBusy(true);
    setProblem(null);
    const result = await post(`/careers/${slug}/goal`);
    if (result.ok) router.refresh();
    else setProblem(result.message);
    setBusy(false);
  }

  return (
    <div className="mt-8 space-y-4">
      {!isGoal && (
        <>
          <Button onClick={choose} disabled={busy}>
            {busy ? "Saving" : "Make this my goal"}
          </Button>
          {currentGoal && (
            <p className="text-lg text-evergreen/75">
              Your goal now is {currentGoal}. It will stay in your profile as a career you’re considering.
            </p>
          )}
        </>
      )}
      <p role="status" className="text-lg font-semibold">
        {isGoal && "✓ This is your goal"}
      </p>
      {isGoal && (
        <Link href="/roadmap" className={buttonStyle()}>
          Open your roadmap
        </Link>
      )}
      <Notice>{problem}</Notice>
    </div>
  );
}
