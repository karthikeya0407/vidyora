"use client";

import { useRouter } from "next/navigation";
import { useId, useRef, useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { create } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import { megabytes, type PdfSummary } from "./pdf";

/** Opens the PDF as soon as it is added. */
export function AddPdf({ largestFile }: { largestFile: number }) {
  const router = useRouter();
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const ready = useReady();
  const [adding, startAdding] = useTransition();
  const [problem, setProblem] = useState<string | null>(null);

  function add(file: File | undefined) {
    if (!file) return;
    setProblem(null);
    if (file.size > largestFile) {
      return setProblem(`This PDF is larger than ${megabytes(largestFile)}. Choose a smaller one.`);
    }
    startAdding(async () => {
      const result = await create<PdfSummary>("/pdfs", file);
      if (!result.ok) return setProblem(result.message);
      router.push(`/learn/pdfs/${result.made.id}`);
    });
  }

  return (
    <div className="space-y-4">
      <input
        ref={input}
        id={id}
        type="file"
        accept=".pdf,application/pdf"
        aria-label="Choose a PDF"
        className="hidden"
        onChange={({ target }) => {
          add(target.files?.[0]);
          target.value = ""; // so the same file can be chosen again
        }}
      />
      <Button onClick={() => input.current?.click()} disabled={adding || !ready}>
        {adding ? "Adding your PDF" : "Add a PDF"}
      </Button>
      <Notice>{problem}</Notice>
    </div>
  );
}
