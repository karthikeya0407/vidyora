import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { GoalButton } from "@/features/careers/goal-button";
import { EDUCATION, type Job } from "@/features/jobs/job";
import { OnetCredit } from "@/features/jobs/onet-credit";
import type { Profile } from "@/features/onboarding/profile";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Job | VIDYORA" };

type Params = Promise<{ slug: string }>;

export default function JobPage({ params }: { params: Params }) {
  return (
    <div className="max-w-3xl">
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
  const { slug } = await params;
  if (!/^[a-z0-9-]{1,100}$/.test(slug)) notFound();
  const [job, profile] = await Promise.all([readPrivate<Job>(`/jobs/${slug}`), readPrivate<Profile>("/profile")]);
  return (
    <>
      <h1 className="type-display mt-6 text-4xl break-words sm:text-5xl">{job.title}</h1>
      <p className="mt-4">
        <Link
          href={`/careers?${new URLSearchParams({ field: job.field })}`}
          className="text-lg underline underline-offset-4"
        >
          {job.field}
        </Link>
      </p>
      <p className="mt-6 rounded-lg border-2 border-dashed border-evergreen/75 p-4 text-lg">
        <strong>Not checked for India yet.</strong> This page comes from a United States government list. The work is
        often similar, but the courses, exams and rules in your country can be different.
      </p>
      <p className="mt-6 text-xl text-evergreen/85">{job.summary}</p>
      <GoalButton address={`/jobs/${slug}/goal`} title={job.title} currentGoal={profile.goal.goal} />

      {job.education && (
        <section aria-labelledby="education" className="mt-14">
          <h2 id="education" className="text-2xl font-semibold">
            Education it usually needs in the United States
          </h2>
          <p className="mt-4 text-lg font-semibold">{EDUCATION[job.education].short}</p>
          <p className="mt-1 text-lg">{EDUCATION[job.education].long}</p>
        </section>
      )}
      {job.tasks.length > 0 && (
        <section aria-labelledby="tasks" className="mt-14">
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
