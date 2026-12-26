"use client";

import { useRouter } from "next/navigation";
import { useId, useState, useTransition, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";

const LONGEST = 500;

export function AskForm({ start, ideas, left, aDay }: { start: string; ideas: string[]; left: number; aDay: number }) {
  const id = useId();
  const router = useRouter();
  const [question, setQuestion] = useState(start);
  const [problem, setProblem] = useState<string | null>(null);
  const [answered, setAnswered] = useState(false);
  const [busy, startAsking] = useTransition();

  function ask(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setProblem(null);
    setAnswered(false);
    startAsking(async () => {
      const result = await post("/advice/questions", { question });
      if (!result.ok) return setProblem(result.message);
      setQuestion("");
      setAnswered(true);
      router.refresh();
    });
  }

  return (
    <form onSubmit={ask} className="mt-8">
      <label htmlFor={id} className="block text-xl font-semibold">
        Your question
      </label>
      <p id={`${id}-hint`} className="mt-1 text-lg text-evergreen/75">
        Don’t type private details, such as a full name, phone number or address.
      </p>
      <textarea
        id={id}
        aria-describedby={`${id}-hint`}
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        required
        minLength={3}
        maxLength={LONGEST}
        rows={4}
        readOnly={busy}
        className="mt-3 w-full rounded-lg border-2 border-slate bg-white px-4 py-3 text-lg"
      />
      <div role="group" aria-label="Ideas for a question" className="mt-3 flex flex-wrap gap-3">
        {ideas.map((idea) => (
          <button
            key={idea}
            type="button"
            disabled={busy}
            onClick={() => setQuestion(idea)}
            className="min-h-11 rounded-3xl border-2 border-evergreen/50 px-5 py-1.5 text-left text-lg hover:border-evergreen"
          >
            {idea}
          </button>
        ))}
      </div>
      <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3">
        <Button type="submit" disabled={busy || left === 0}>
          {busy ? "Writing an answer" : "Ask"}
        </Button>
        <p className="text-lg">
          {left === 0 ? "You’ve used all your questions for now. Try tomorrow." : `${left} of ${aDay} questions left today`}
        </p>
      </div>
      <p role="status" className="mt-4 text-lg font-semibold empty:hidden">
        {busy ? "This can take up to half a minute." : answered && "Your answer is below."}
      </p>
      <Notice>{problem}</Notice>
    </form>
  );
}
