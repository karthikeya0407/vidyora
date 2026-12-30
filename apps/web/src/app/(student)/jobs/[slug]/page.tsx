import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { Portrait } from "@/components/student/portrait";
import { GoalButton } from "@/features/careers/goal-button";
import { EDUCATION, type Job } from "@/features/jobs/job";
import { OnetCredit } from "@/features/jobs/onet-credit";
import type { Profile } from "@/features/onboarding/profile";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ slug: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readJob(params: Params) {
  const { slug } = await params;
  if (!/^[a-z0-9-]{1,100}$/.test(slug)) notFound();
  return readPrivate<Job>(`/jobs/${slug}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readJob(params)).title} | VIDYORA` };
}

export default function JobPage({ params }: { params: Params }) {
  return (
    <div className="max-w-4xl">
      <Link href="/careers" className="text-lg font-semibold underline underline-offset-4">
        All careers
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening this job</p>}>
        <Details params={params} />
      </Suspense>
    </div>
  );
}

async function Details({ params }: { params: Params }) {
  const [job, profile] = await Promise.all([readJob(params), readPrivate<Profile>("/profile")]);
  const { slug } = await params;
  return (
    <>
      <div className="mt-6 flex items-center gap-5">
        <Portrait field={job.field} size="large" />
        <h1 className="type-display min-w-0 text-3xl break-words sm:text-4xl">{job.title}</h1>
      </div>
      <p className="mt-4">
        <Link
          href={`/careers?${new URLSearchParams({ field: job.field })}`}
          className="text-lg underline underline-offset-4"
        >
          {job.field}
        </Link>
      </p>
      <p className="mt-6 rounded-2xl border-2 border-dashed border-evergreen/75 p-4 text-lg">
        <strong>Not checked for India yet.</strong> This page comes from a United States government list. The work is
        often similar, but the courses, exams and rules in your country can be different.
      </p>
      <p className="mt-6 text-xl text-evergreen/85">{job.summary}</p>
      <GoalButton address={`/jobs/${slug}/goal`} title={job.title} currentGoal={profile.goal.goal} />

      {job.education && (
        <section aria-labelledby="education" className="panel mt-8 p-5 sm:p-7">
          <h2 id="education" className="text-2xl font-semibold">
            Education it usually needs in the United States
          </h2>
          <p className="mt-4 text-lg font-semibold">{EDUCATION[job.education].short}</p>
          <p className="mt-1 text-lg">{EDUCATION[job.education].long}</p>
        </section>
      )}
      {job.tasks.length > 0 && (
        <section aria-labelledby="tasks" className="panel mt-4 p-5 sm:p-7">
          <h2 id="tasks" className="text-2xl font-semibold">
            What the work is like
          </h2>
          <ul className="mt-4 list-disc space-y-2 pl-6 text-lg marker:text-bright">
            {job.tasks.map((task) => (
              <li key={task}>{task}</li>
            ))}
          </ul>
        </section>
      )}
      <p className="mt-10 text-lg">
        <a
          href={`https://www.onetonline.org/link/summary/${job.code}`}
          target="_blank"
          rel="noreferrer"
          className="font-semibold underline underline-offset-4"
        >
          Read more on O*NET OnLine
          <span className="sr-only"> (opens in a new tab)</span>
        </a>
      </p>
      <OnetCredit />
    </>
  );
}
