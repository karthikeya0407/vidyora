import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import type { Writing } from "@/features/assignments/assignment";
import { GetFeedback } from "@/features/assignments/get-feedback";
import { TaskText } from "@/features/assignments/task-text";
import { WritingButtons } from "@/features/assignments/writing-buttons";
import { day } from "@/features/careers/sources";
import { AnswerText } from "@/features/chat/answer-text";
import { Help } from "@/features/chat/help";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ id: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readWriting(params: Params) {
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/.test(id)) notFound();
  return readPrivate<Writing>(`/assignments/writings/${id}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readWriting(params)).task.title} | VIDYORA` };
}

export default function WritingPage({ params }: { params: Params }) {
  return (
    <div className="max-w-4xl">
      <Link href="/practice/assignments" className="text-lg font-semibold underline underline-offset-4">
        All assignments
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening your writing</p>}>
        <YourWriting params={params} />
      </Suspense>
    </div>
  );
}

async function YourWriting({ params }: { params: Params }) {
  const { id } = await params;
  const writing = await readWriting(params);
  const { task, text, words, checks, handed_in_at, has_draft } = writing;
  const open = task.checks.filter((check) => !checks.includes(check));
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">{task.title}</h1>
      <p className="mt-3 text-lg text-evergreen/85">
        {task.kind}, handed in on {day(handed_in_at)}
      </p>

      <Feedback writing={writing} />

      <section aria-labelledby="text" className="panel mt-4 p-5 text-lg sm:p-6">
        <h2 id="text" className="text-xl font-semibold">
          Your answer
        </h2>
        <p className="text-evergreen/75">
          {words} {words === 1 ? "word" : "words"}. The task asked for {task.words[0]} to {task.words[1]}.
        </p>
        <p className="mt-3 max-w-prose leading-relaxed break-words whitespace-pre-wrap">{text}</p>
      </section>

      <section aria-labelledby="checks" className="panel mt-4 p-5 text-lg sm:p-6">
        <h2 id="checks" className="text-xl font-semibold">
          Your own check
        </h2>
        <p className="mt-1">
          {open.length === 0
            ? "You ticked every point."
            : `You ticked ${task.checks.length - open.length} of ${task.checks.length} points. Look at these in your next version:`}
        </p>
        {open.length > 0 && (
          <ul className="mt-2 list-disc space-y-1 pl-6">
            {open.map((check) => (
              <li key={check}>{check}</li>
            ))}
          </ul>
        )}
      </section>

      <details className="panel mt-4 p-5 text-lg sm:p-6">
        <summary className="cursor-pointer text-xl font-semibold">The task</summary>
        <div className="mt-3">
          <TaskText task={task} />
        </div>
      </details>

      <WritingButtons id={id} task={task.id} text={text} hasDraft={has_draft} />
      <Help />
    </>
  );
}

function Feedback({ writing: { id, feedback, ai } }: { writing: Writing }) {
  // A sample makes room for real feedback once the real AI is connected.
  const old = feedback?.practice && ai.available && !ai.practice;
  const canAsk = !feedback || old;
  return (
    <section aria-labelledby="feedback" className="panel mt-6 p-5 text-lg sm:p-6">
      <h2 id="feedback" className="mb-2 text-xl font-semibold">
        Feedback
      </h2>
      {feedback && !old && (
        <>
          <AnswerText>{feedback.text}</AnswerText>
          {!feedback.finished && <p className="mt-3">The feedback was too long and stops here.</p>}
          {!feedback.practice && (
            <p className="mt-4 text-evergreen/75">An AI wrote this, and it can be wrong. It is not an exam mark.</p>
          )}
        </>
      )}
      {canAsk && !ai.available && <p>Feedback is not available right now. Your own check below still helps.</p>}
      {canAsk && ai.available && !ai.agreed && (
        <p>
          An AI can tell you what works and what to improve. It is off now.{" "}
          <Link href="/chat" className="font-semibold underline underline-offset-4">
            Read what it does and turn it on
          </Link>
          , then come back here. Your writing is safe.
        </p>
      )}
      {canAsk && ai.available && ai.agreed && (
        <>
          <p className="max-w-prose">
            {ai.practice ? (
              <>
                <strong>Practice mode.</strong> The real AI is not connected yet. You will see a sample, and your
                writing stays in VIDYORA.
              </>
            ) : (
              `Your answer and the task go to ${ai.company}, the company that runs the AI. Your name and profile do not.`
            )}
          </p>
          <GetFeedback writing={id} name={ai.practice ? "Show a sample" : "Get feedback"} />
        </>
      )}
    </section>
  );
}
