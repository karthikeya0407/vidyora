import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { day } from "@/features/careers/sources";
import type { PracticeHome, Subject } from "@/features/practice/practice";
import { StartButtons } from "@/features/practice/start-buttons";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Practice | VIDYORA" };

export default function PracticePage() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">Practice</h1>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening your practice</p>}>
        <Practice />
      </Suspense>
    </>
  );
}

async function Practice() {
  const { questions, minutes, subjects, open, past } = await readPrivate<PracticeHome>("/practice");
  return (
    <>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Short tests of {questions} questions, with every answer explained. These subjects come up in many bank, railway
        and government exams. We wrote the questions ourselves. They are not past papers, and the real exams are
        longer and often harder.
      </p>
      {open && (
        <section aria-labelledby="open" className="panel mt-6 p-5 sm:p-6">
          <h2 id="open" className="text-2xl font-semibold">
            Your {open.subject} test is still open
          </h2>
          <p className="mt-1 mb-5 text-lg text-evergreen/85">Finish it before you start another one.</p>
          <Link href={`/practice/${open.id}`} className={buttonStyle()}>
            Continue the test
          </Link>
        </section>
      )}
      <div className="mt-6 grid gap-4 xl:grid-cols-3">
        {subjects.map((subject) => (
          <SubjectPanel key={subject.id} subject={subject}>
            {!open && <StartButtons subject={subject.id} name={subject.name} minutes={minutes} />}
          </SubjectPanel>
        ))}
      </div>
      {past.length > 0 && (
        <section aria-labelledby="past" className="panel mt-4 overflow-clip">
          <h2 id="past" className="px-5 py-4 text-xl font-semibold sm:px-6">
            Your finished tests
          </h2>
          <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
            {past.map(({ id, subject, finished_at, right, total }) => (
              <li key={id} className="flex flex-wrap items-center gap-x-6 gap-y-1 px-5 py-3 text-lg sm:px-6">
                <Link href={`/practice/${id}`} className="font-semibold underline underline-offset-4">
                  {subject}
                  <span className="sr-only">
                    {" "}
                    on {day(finished_at)}, {right} of {total}
                  </span>
                </Link>
                <span className="text-evergreen/75">{day(finished_at)}</span>
                <span className="ml-auto font-semibold">
                  {right} of {total}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

function SubjectPanel({ subject, children }: { subject: Subject; children: React.ReactNode }) {
  const { id, name, about, topics } = subject;
  const started = topics.some(({ asked }) => asked > 0);
  return (
    <section aria-labelledby={id} className="panel flex flex-col p-5 sm:p-6">
      <h2 id={id} className="text-2xl font-semibold">
        {name}
      </h2>
      <p className="mt-1 text-lg text-evergreen/85">{about}</p>
      {started && (
        <>
          <h3 className="mt-5 font-semibold">Your last tests</h3>
          <ul className="mt-2 space-y-3">
            {topics.map((topic) => (
              <li key={topic.name}>
                <p className="flex flex-wrap justify-between gap-x-4">
                  <span>
                    {topic.name}
                    {topic.weak && <strong className="font-semibold"> (study this again)</strong>}
                  </span>
                  <span className="text-evergreen/75">
                    {topic.asked ? `${topic.right} of ${topic.asked}` : "Not asked yet"}
                  </span>
                </p>
                <span aria-hidden="true" className="mt-1 block h-2 overflow-clip rounded-full bg-mist">
                  <span
                    className={`block h-full rounded-full ${topic.weak ? "bg-olive" : "bg-bright"}`}
                    style={{ width: `${topic.asked ? (100 * topic.right) / topic.asked : 0}%` }}
                  />
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="mt-auto">{children}</div>
    </section>
  );
}
