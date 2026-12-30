import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { toStudyAgain, type Part, type PracticeTest, type Question } from "@/features/practice/practice";
import { RunningTest } from "@/features/practice/running-test";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ id: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readTest(params: Params) {
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/.test(id)) notFound();
  return readPrivate<PracticeTest>(`/practice/tests/${id}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readTest(params)).subject} | VIDYORA` };
}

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
  const test = await readTest(params);
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">
        {test.subject}
        {test.finished ? " results" : !test.parts.length && " test"}
      </h1>
      {test.finished ? <Results test={test} /> : <RunningTest key={test.part} test={test} />}
    </>
  );
}

function Results({ test: { right, questions, parts, marks, out_of } }: { test: PracticeTest }) {
  const again = toStudyAgain(questions);
  return (
    <>
      <div className="panel mt-6 p-5 sm:p-6">
        <p role="status" className="text-2xl font-semibold">
          {out_of ? `${marks} of ${out_of} marks` : `${right} of ${questions.length} right`}
        </p>
        <p className="mt-1 mb-5 text-lg text-evergreen/85">
          {again.length ? `Study these first: ${again.join(", ")}.` : "Every answer is right."}{" "}
          {out_of
            ? "Each wrong answer took away a quarter of its marks, as in the real exam."
            : "Wrong answers take no marks away here, but in many real exams they do."}
        </p>
        {parts.length > 0 && <PartTable parts={parts} />}
        <Link href="/practice" className={buttonStyle()}>
          Take another test
        </Link>
      </div>
      {parts.length ? (
        parts.map(({ name }, place) => (
          <details key={name} className="mt-4">
            <summary className="panel min-h-12 cursor-pointer px-5 py-4 text-xl font-semibold sm:px-6">
              {name}: answers and explanations
            </summary>
            <Answers questions={questions.filter(({ part }) => part === place)} />
          </details>
        ))
      ) : (
        <Answers questions={questions} />
      )}
    </>
  );
}

function PartTable({ parts }: { parts: Part[] }) {
  return (
    <table className="mb-6 w-full text-left text-lg">
      <thead className="text-evergreen/75">
        <tr>
          {["Part", "Right", "Wrong", "Empty", "Marks"].map((name) => (
            <th key={name} scope="col" className="py-2 pr-3 font-normal">
              {name}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {parts.map(({ name, questions, right, wrong, marks, out_of }) => (
          <tr key={name} className="border-t border-evergreen/10">
            <th scope="row" className="py-2 pr-3 font-semibold">
              {name}
            </th>
            <td className="pr-3">{right}</td>
            <td className="pr-3">{wrong}</td>
            <td className="pr-3">{questions - (right ?? 0) - (wrong ?? 0)}</td>
            <td>
              {marks} of {out_of}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Answers({ questions }: { questions: Question[] }) {
  return (
    <ol className="mt-4 space-y-4">
      {questions.map((question, index) => (
        <Answer key={question.id} question={question} number={index + 1} />
      ))}
    </ol>
  );
}

function Answer({
  question: { topic, passage, question, options, chosen, answer, why, source },
  number,
}: {
  question: Question;
  number: number;
}) {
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
      {passage && <p className="my-3 max-w-prose rounded-lg bg-mist px-4 py-3">{passage}</p>}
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
      <div className="mt-3 rounded-lg bg-mist px-4 py-3">
        <p>{why}</p>
        {source && (
          <p className="mt-1">
            Source:{" "}
            <a href={source.url} target="_blank" rel="noreferrer" className="underline underline-offset-4">
              {source.name}
              <span className="sr-only"> (opens a new tab)</span>
            </a>
          </p>
        )}
      </div>
    </li>
  );
}
