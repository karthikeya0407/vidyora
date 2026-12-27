import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Portrait } from "@/components/student/portrait";
import { buttonStyle } from "@/components/ui/button";
import { educationLevels, labelOf } from "@/features/onboarding/choices";
import { STEPS, type Profile } from "@/features/onboarding/profile";
import { daysLeft, duration, minutesOf, tasksText, weekday, type Plan } from "@/features/plan/plan";
import { tipFor } from "@/features/plan/tips";
import { count, type Roadmap } from "@/features/roadmap/roadmap";
import { readPrivate } from "@/lib/backend";
import { getCurrentUser } from "@/lib/current-user";

export const metadata: Metadata = { title: "Dashboard | VIDYORA" };

export default function DashboardPage() {
  return (
    <Suspense fallback={<p className="text-lg text-evergreen/75">Opening your dashboard</p>}>
      <Dashboard />
    </Suspense>
  );
}

async function Dashboard() {
  const [user, profile, roadmap, plan] = await Promise.all([
    getCurrentUser(),
    readPrivate<Profile>("/profile"),
    readPrivate<Roadmap>("/roadmap"),
    readPrivate<Plan>("/plan"),
  ]);
  return (
    <>
      <h1 className="type-display text-3xl break-words sm:text-4xl">Welcome, {user.display_name}</h1>
      {profile.next_step ? (
        <Continue step={profile.next_step} tip={tipFor(plan.today)} />
      ) : (
        <Journey profile={profile} roadmap={roadmap} plan={plan} />
      )}
    </>
  );
}

function Continue({ step, tip }: { step: NonNullable<Profile["next_step"]>; tip: string }) {
  const done = STEPS.findIndex(({ id }) => id === step);
  return (
    <>
      <p className="mt-8 max-w-3xl text-2xl leading-snug font-semibold sm:text-4xl">
        Big dreams are made of small steps. Let’s find yours, and take the first one today.
      </p>
      <p className="mt-6 mb-8 max-w-prose text-lg text-evergreen/85">
        {done === 0
          ? "Six short questions tell us where you are now and where you want to go. Skip any you don’t want to answer."
          : `Your answers so far are saved. ${STEPS.length - done} of ${STEPS.length} questions left.`}
      </p>
      <Link href={`/onboarding/${step}`} className={buttonStyle()}>
        {done === 0 ? "Tell us about you" : "Continue"}
      </Link>
      <section aria-labelledby="tip" className="mt-14 max-w-2xl">
        <h2 id="tip" className="text-lg text-evergreen/85">
          Study tip for today
        </h2>
        <p className="mt-1 text-xl font-semibold sm:text-2xl">{tip}</p>
      </section>
    </>
  );
}

function Journey({ profile, roadmap, plan }: { profile: Profile; roadmap: Roadmap; plan: Plan }) {
  const { studies, goal, place } = profile;
  const now = studies.education_detail ?? labelOf(educationLevels(place.country_code), studies.education_level);
  return (
    <>
      <div className="panel mt-6 grid gap-x-6 gap-y-3 p-5 sm:grid-cols-[minmax(0,14rem)_minmax(3rem,1fr)_minmax(0,24rem)] sm:items-center sm:p-6">
        <p>
          <span className="block text-evergreen/75">Where you are</span>
          <span className="text-xl font-semibold break-words">{now ?? "Not answered yet"}</span>
        </p>
        <span className="flex items-center" aria-hidden="true">
          <span className="size-3 rounded-full border-2 border-bright" />
          <span className="route-line h-0.5 flex-1" />
          <span className="size-3 rounded-full bg-bright" />
        </span>
        <div className="flex items-center gap-4">
          {roadmap.career && <Portrait field={roadmap.career.field} career={roadmap.career.slug} />}
          <p className="min-w-0">
            <span className="block text-evergreen/75">Where you want to be</span>
            <span className="text-2xl font-semibold break-words">
              {goal.goal ?? (goal.goal_undecided ? "Still exploring" : "Not answered yet")}
            </span>
          </p>
        </div>
      </div>
      <Today plan={plan} />
      <NextStep roadmap={roadmap} />
    </>
  );
}

function Today({ plan: { state, tasks, next_day, exam } }: { plan: Plan }) {
  const left = tasks.filter(({ done }) => !done);
  return (
    <section
      aria-labelledby="today"
      className="panel mt-4 flex flex-wrap items-center gap-x-8 gap-y-5 p-5 text-lg sm:p-7"
    >
      <div className="min-w-0 flex-1 basis-72">
        <h2 id="today" className="text-evergreen/85">
          Today
        </h2>
        {exam && exam.days_left > 0 && (
          <p className="font-semibold">
            {exam.name} is {daysLeft(exam.days_left)}
          </p>
        )}
        {left.length > 0 ? (
          <>
            <p className="mt-1 text-2xl font-semibold break-words">{left[0].title}</p>
            <p className="mt-1 text-evergreen/85">
              {tasksText(left.length)} left, {duration(minutesOf(left))}
            </p>
          </>
        ) : (
          <>
            <p className="mt-1 text-2xl font-semibold">
              {state === "exam"
                ? `Good luck in ${exam?.name}`
                : state === "break"
                  ? "You are on a break"
                  : state === "rest"
                    ? "Rest day"
                    : "Nothing left to do"}
            </p>
            <p className="mt-1 text-evergreen/85">Your next plan is ready on {weekday(next_day)}.</p>
          </>
        )}
      </div>
      <Link href="/plan" className={buttonStyle()}>
        Open your plan
      </Link>
    </section>
  );
}

function NextStep({ roadmap: { career, steps, next_key } }: { roadmap: Roadmap }) {
  if (!career) {
    return (
      <div className="panel mt-4 p-5 sm:p-7">
        <p className="mb-6 max-w-prose text-lg text-evergreen/85">
          Choose one of the careers we have checked steps for, and your roadmap will appear here.
        </p>
        <Link href="/careers" className={buttonStyle()}>
          Explore careers
        </Link>
      </div>
    );
  }
  const next = steps.find(({ key }) => key === next_key);
  const later = steps.filter(({ key, progress }) => key !== next_key && !progress);
  return (
    <>
      <section aria-labelledby="next-step" className="panel mt-4 p-5 sm:p-7">
        <h2 id="next-step" className="text-lg text-evergreen/85">
          {next ? "Your next step" : "Every confirmed step is behind you"}
        </h2>
        {next && (
          <>
            <p className="mt-1 text-3xl font-semibold">{next.heading}</p>
            <p className="mt-2 text-lg text-evergreen/85">{next.detail}</p>
          </>
        )}
        <p className="mt-4 mb-6 text-lg">{count(steps).text}</p>
        <p className="flex flex-wrap gap-4">
          <Link href="/roadmap" className={buttonStyle()}>
            Open your roadmap
          </Link>
        </p>
      </section>
      {later.length > 0 && (
        <section aria-labelledby="later" className="panel mt-4 overflow-clip">
          <h2 id="later" className="px-5 py-4 text-lg font-semibold sm:px-7">
            After that
          </h2>
          <ol className="divide-y divide-evergreen/10 border-t border-evergreen/10">
            {later.map(({ key, heading }) => (
              <li key={key} className="flex items-center gap-4 px-5 py-3 text-lg sm:px-7">
                <span aria-hidden="true" className="size-3 shrink-0 rounded-full border-2 border-bright" />
                {heading}
              </li>
            ))}
          </ol>
        </section>
      )}
    </>
  );
}
