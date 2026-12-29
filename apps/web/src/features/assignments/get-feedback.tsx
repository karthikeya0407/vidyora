"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { AnswerText } from "@/features/chat/answer-text";
import { readAnswer } from "@/lib/read-answer";
import { useReady } from "@/lib/use-ready";

const CUT_OFF =
  "The connection stopped during the feedback. VIDYORA may still finish it, so open this page again in a minute.";

export function GetFeedback({ writing, name }: { writing: string; name: string }) {
  const router = useRouter();
  const ready = useReady();
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const reading = useRef<AbortController | null>(null);

  // Leaving only stops the reading. VIDYORA still finishes and saves the feedback.
  useEffect(
    () => () => {
      reading.current?.abort();
      setBusy(false);
      setText("");
    },
    [],
  );

  async function ask() {
    const controller = new AbortController();
    reading.current = controller;
    setProblem(null);
    setBusy(true);
    const result = await readAnswer(
      `/assignments/writings/${writing}/feedback`,
      {},
      (piece) => {
        if (!controller.signal.aborted) setText((now) => now + piece);
      },
      controller.signal,
      CUT_OFF,
    );
    if (controller.signal.aborted) return;
    if (!result.ok) {
      setBusy(false);
      setText("");
      setProblem(result.message);
    }
    router.refresh();
  }

  return (
    <div className="mt-4 space-y-4">
      {!busy && (
        <Button onClick={() => void ask()} disabled={!ready}>
          {name}
        </Button>
      )}
      <p role="status" className="font-semibold empty:hidden">
        {busy && "Getting your feedback"}
      </p>
      {text && <AnswerText>{text}</AnswerText>}
      <Notice>{problem}</Notice>
    </div>
  );
}
