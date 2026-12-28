import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { day } from "@/features/careers/sources";
import { sum, type Exam, type PracticeHome, type Subject } from "@/features/practice/practice";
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
  const { questions, minutes, subjects, open, past, exams } = await readPrivate<PracticeHome>("/practice");
  return (
    <>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Short tests of {questions} questions and full-length exams, with every answer explained. We wrote the questions
        ourselves. They are not past papers, and the real exams are often harder.
      </p>
      {open && (
        <section aria-labelledby="open" className="panel mt-6 p-5 sm:p-6">
          <h2 id="open" className="text-2xl font-semibold">
            Your test is still open: {open.subject}
          </h2>
          <p className="mt-1 mb-5 text-lg text-evergreen/85">Finish it before you start another one.</p>
          <Link href={`/practice/${open.id}`} className={buttonStyle()}>
            Continue the test
          </Link>
        </section>
      )}
      <Exams exams={exams} />
      <section aria-labelledby="assignments" className="panel mt-4 p-5 text-lg sm:p-6">
        <h2 id="assignments" className="text-xl font-semibold">
          Assignments
        </h2>
        <p className="mt-1 mb-5 max-w-prose text-evergreen/85">
          Write essays, emails, reports and more, as in the written papers of bank and civil services exams. Check your
          own work, then get feedback.
        </p>
        <Link href="/practice/assignments" className={buttonStyle()}>
          See the assignments
        </Link>
      </section>
      <section aria-labelledby="projects" className="panel mt-4 p-5 text-lg sm:p-6">
        <h2 id="projects" className="text-xl font-semibold">
          Projects
        </h2>
        <p className="mt-1 mb-5 max-w-prose text-evergreen/85">
          Make something real for your goal, one step at a time, and add it to your resume.
        </p>
        <Link href="/practice/projects" className={buttonStyle()}>
          See the projects
        </Link>
      </section>
      <h2 className="mt-10 text-2xl font-semibold">Short tests</h2>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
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
            {past.map(({ id, subject, finished_at, right, total, marks, out_of }) => (
              <li key={id} className="flex flex-wrap items-center gap-x-6 gap-y-1 px-5 py-3 text-lg sm:px-6">
                <Link href={`/practice/${id}`} className="font-semibold underline underline-offset-4">
                  {subject}
                  <span className="sr-only"> on {day(finished_at)}</span>
                </Link>
                <span className="text-evergreen/75">{day(finished_at)}</span>
                <span className="ml-auto font-semibold">
                  {out_of ? `${marks} of ${out_of} marks` : `${right} of ${total} right`}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

function Exams({ exams }: { exams: Exam[] }) {
  return (
    <section aria-labelledby="exams" className="panel mt-6 overflow-clip">
      <h2 id="exams" className="px-5 py-4 text-xl font-semibold sm:px-6">
        Full-length exams
      </h2>
      <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
        {exams.map(({ id, name, about, parts }) => (
          <li key={id} className="flex flex-wrap items-center gap-x-6 gap-y-1 px-5 py-4 text-lg sm:px-6">
            <div className="grow">
              <Link href={`/practice/exams/${id}`} className="font-semibold underline underline-offset-4">
                {name}
              </Link>
              <p className="text-evergreen/75">{about}</p>
            </div>
            <p>
              {sum(parts.map(({ questions }) => questions))} questions, {sum(parts.map(({ minutes }) => minutes))}{" "}
              minutes
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}

function SubjectPanel({ subject, children }: { subject: Subject; children: React.ReactNode }) {
  const { id, name, about, topics } = subject;
  const started = topics.some(({ asked }) => asked > 0);
  return (
    <section aria-labelledby={id} className="panel flex flex-col p-5 sm:p-6">
      <h3 id={id} className="text-xl font-semibold">
        {name}
      </h3>
      <p className="mt-1 text-lg text-evergreen/85">{about}</p>
      {started && (
        <>
          <h4 className="mt-5 font-semibold">Your last tests</h4>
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
