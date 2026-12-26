import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { toStudyAgain, type PracticeTest, type Question } from "@/features/practice/practice";
import { RunningTest } from "@/features/practice/running-test";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Practice test | VIDYORA" };

type Params = Promise<{ id: string }>;

export default function TestPage({ params }: { params: Params }) {
  return (
    <div className="max-w-4xl">
      <Link href="/practice" className="text-lg font-semibold underline underline-offset-4">
        All practice
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the test</p>}>
        <Test params={params} />
      </Suspense>
    </div>
  );
}

async function Test({ params }: { params: Params }) {
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/.test(id)) notFound();
  const test = await readPrivate<PracticeTest>(`/practice/tests/${id}`);
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">
        {test.subject} {test.finished ? "results" : "test"}
      </h1>
      {test.finished ? <Results test={test} /> : <RunningTest key={id} test={test} />}
    </>
  );
}

function Results({ test: { right, questions } }: { test: PracticeTest }) {
  const again = toStudyAgain(questions);
  return (
    <>
      <div className="panel mt-6 p-5 sm:p-6">
        <p role="status" className="text-2xl font-semibold">
          {right} of {questions.length} right
        </p>
        <p className="mt-1 mb-5 text-lg text-evergreen/85">
          {again.length ? `Study again: ${again.join(", ")}.` : "Every answer is right."} Wrong answers take no marks
          away here, but in many real exams they do.
        </p>
        <Link href="/practice" className={buttonStyle()}>
          Take another test
        </Link>
      </div>
      <ol className="mt-4 space-y-4">
        {questions.map((question, index) => (
          <Answer key={question.id} question={question} number={index + 1} />
        ))}
      </ol>
    </>
  );
}

function Answer({ question: { topic, question, options, chosen, answer, why }, number }: { question: Question; number: number }) {
  const result = chosen === null ? "No answer" : chosen === answer ? "Right" : "Wrong";
  return (
    <li className="panel p-5 text-lg sm:p-6">
      <p className="flex flex-wrap justify-between gap-x-4 text-evergreen/75">
        {topic}
        <span className="font-semibold text-evergreen">
          <span aria-hidden="true">{result === "Right" ? "✓ " : result === "Wrong" ? "✗ " : ""}</span>
          {result}
        </span>
      </p>
      <h2 className="mt-1 text-xl font-semibold">
        {number}. {question}
      </h2>
      <dl className="mt-3 grid gap-x-6 gap-y-1 sm:grid-cols-[auto_1fr]">
        {chosen !== null && chosen !== answer && (
          <>
            <dt className="text-evergreen/75">Your answer</dt>
            <dd>{options[chosen]}</dd>
          </>
        )}
        <dt className="text-evergreen/75">Correct answer</dt>
        <dd className="font-semibold">{answer !== null && options[answer]}</dd>
      </dl>
      <p className="mt-3 rounded-lg bg-mist px-4 py-3">{why}</p>
    </li>
  );
}
