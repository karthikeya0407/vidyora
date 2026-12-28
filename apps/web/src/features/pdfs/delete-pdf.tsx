"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";

export function DeletePdf({ id }: { id: string }) {
  const router = useRouter();
  const [sure, setSure] = useState(false);
  const [busy, startDeleting] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  if (!sure) {
    return (
      <button type="button" onClick={() => setSure(true)} className="py-2 text-lg underline underline-offset-4">
        Delete this PDF
      </button>
    );
  }
  const remove = () =>
    startDeleting(async () => {
      const result = await post(`/pdfs/${id}/delete`);
      if (!result.ok) return setProblem(result.message);
      router.replace("/learn/pdfs");
      router.refresh();
    });
  return (
    <div className="w-full max-w-xl space-y-4 rounded-2xl border-2 border-dashed border-evergreen/75 p-5">
      <p className="text-lg">Delete this PDF, its notes and its pages in your chats? They cannot be brought back.</p>
      <div className="flex flex-wrap gap-4">
        <Button onClick={remove} disabled={busy} autoFocus>
          {busy ? "Deleting" : "Delete"}
        </Button>
        <Button look="quiet" onClick={() => setSure(false)} disabled={busy}>
          Keep it
        </Button>
      </div>
      <Notice>{problem}</Notice>
    </div>
  );
}
