import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import type { AssignmentsHome, Kind } from "@/features/assignments/assignment";
import { PastWritings } from "@/features/assignments/past-writings";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Assignments | VIDYORA" };

export default function AssignmentsPage() {
  return (
    <>
      <Link href="/practice" className="text-lg font-semibold underline underline-offset-4">
        All practice
      </Link>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">Assignments</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Practise the writing that exams and jobs ask for. Your words save as you type, and you can try each task as
        often as you like. We wrote the tasks ourselves. The number of words is our advice, not an exam rule.
      </p>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the assignments</p>}>
        <Assignments />
      </Suspense>
    </>
  );
}

async function Assignments() {
  const { kinds, past } = await readPrivate<AssignmentsHome>("/assignments");
  return (
    <>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        {kinds.map((kind) => (
          <KindPanel key={kind.id} kind={kind} />
        ))}
      </div>
      <PastWritings past={past} name="What you handed in" />
    </>
  );
}

function KindPanel({ kind: { id, name, about, used_in, sources, tasks } }: { kind: Kind }) {
  return (
    <section aria-labelledby={id} className="panel flex flex-col overflow-clip text-lg">
      <div className="grow p-5 sm:p-6">
        <h2 id={id} className="text-xl font-semibold">
          {name}
        </h2>
        <p className="mt-1">{about}</p>
        <p className="mt-3 text-evergreen/75">
          {used_in} {sources.length > 1 ? "Sources" : "Source"}:{" "}
          {sources.map(({ name, url }, place) => (
            <span key={url}>
              {place > 0 && ", "}
              <a href={url} target="_blank" rel="noreferrer" className="underline underline-offset-4">
                {name}
                <span className="sr-only"> (opens a new tab)</span>
              </a>
            </span>
          ))}
        </p>
      </div>
      <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
        {tasks.map(({ id, title, words, minutes, has_draft, times_handed_in }) => (
          <li key={id} className="flex flex-wrap items-center gap-x-6 gap-y-1 px-5 py-3 sm:px-6">
            <div className="grow">
              <Link href={`/practice/assignments/${id}`} className="font-semibold underline underline-offset-4">
                {title}
              </Link>
              <p className="text-evergreen/75">
                {words[0]} to {words[1]} words, about {minutes} minutes
              </p>
            </div>
            {(has_draft || times_handed_in > 0) && (
              <p className="font-semibold">{has_draft ? "Started" : "Handed in"}</p>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
