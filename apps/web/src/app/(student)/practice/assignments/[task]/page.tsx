import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import type { TaskPage } from "@/features/assignments/assignment";
import { Editor } from "@/features/assignments/editor";
import { PastWritings } from "@/features/assignments/past-writings";
import { TaskText } from "@/features/assignments/task-text";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ task: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readTask(params: Params) {
  return readPrivate<TaskPage>(`/assignments/tasks/${encodeURIComponent((await params).task)}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readTask(params)).task.title} | VIDYORA` };
}

export default function AssignmentPage({ params }: { params: Params }) {
  return (
    <>
      <Link href="/practice/assignments" className="text-lg font-semibold underline underline-offset-4">
        All assignments
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the assignment</p>}>
        <Assignment params={params} />
      </Suspense>
    </>
  );
}

async function Assignment({ params }: { params: Params }) {
  const { task, draft, past } = await readTask(params);
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">{task.title}</h1>
      <p className="mt-3 text-lg text-evergreen/85">
        {task.kind}, {task.words[0]} to {task.words[1]} words, about {task.minutes} minutes
      </p>
      <div className="mt-6 grid items-start gap-4 xl:grid-cols-2">
        <section aria-labelledby="task" className="panel p-5 text-lg sm:p-6">
          <h2 id="task" className="mb-2 text-xl font-semibold">
            Your task
          </h2>
          <TaskText task={task} />
          <details className="mt-5">
            <summary className="min-h-11 cursor-pointer py-2 font-semibold">Hints</summary>
            <ul className="mt-1 list-disc space-y-2 pl-6">
              {task.hints.map((hint) => (
                <li key={hint}>{hint}</li>
              ))}
            </ul>
          </details>
        </section>
        <Editor key={`${draft.id} ${draft.text}`} task={task} draft={draft} />
      </div>
      <PastWritings past={past} name="Your versions of this task" />
    </>
  );
}
