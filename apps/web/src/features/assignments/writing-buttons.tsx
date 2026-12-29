"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Button, buttonStyle } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post, put } from "@/lib/api";
import { useReady } from "@/lib/use-ready";

type Props = { id: string; task: string; text: string; hasDraft: boolean };

export function WritingButtons({ id, task, text, hasDraft }: Props) {
  const router = useRouter();
  const ready = useReady();
  const [working, begin] = useTransition();
  const busy = working || !ready;
  const [sure, setSure] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const page = `/practice/assignments/${task}`;

  const improve = () =>
    begin(async () => {
      const result = await put(`/assignments/tasks/${task}/draft`, { text, checks: [] });
      if (result.ok) router.push(page);
      else setProblem(result.message);
    });
  const remove = () =>
    begin(async () => {
      const result = await post(`/assignments/writings/${id}/delete`);
      if (result.ok) router.replace("/practice/assignments");
      else setProblem(result.message);
    });

  return (
    <div className="mt-8 space-y-4">
      <div className="flex flex-wrap items-center gap-4">
        {hasDraft ? (
          <Link href={page} className={buttonStyle()}>
            Continue your new version
          </Link>
        ) : (
          <Button onClick={improve} disabled={busy}>
            Write a better version
          </Button>
        )}
        {sure ? (
          <>
            <Button look="quiet" onClick={remove} disabled={busy} autoFocus>
              Delete for good
            </Button>
            <Button look="quiet" onClick={() => setSure(false)} disabled={busy}>
              Keep it
            </Button>
          </>
        ) : (
          <Button look="quiet" onClick={() => setSure(true)} disabled={busy}>
            Delete this version
          </Button>
        )}
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
