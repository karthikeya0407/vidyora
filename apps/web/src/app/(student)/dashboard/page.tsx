import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { educationLevels, labelOf } from "@/features/onboarding/choices";
import { STEPS, type Profile } from "@/features/onboarding/profile";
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
  const [user, profile, roadmap] = await Promise.all([
    getCurrentUser(),
    readPrivate<Profile>("/profile"),
    readPrivate<Roadmap>("/roadmap"),
  ]);
  return (
    <>
      <h1 className="type-display text-4xl break-words sm:text-5xl">Welcome, {user.display_name}</h1>
      {profile.next_step ? <Continue step={profile.next_step} /> : <Journey profile={profile} roadmap={roadmap} />}
    </>
  );
}

function Continue({ step }: { step: NonNullable<Profile["next_step"]> }) {
  const done = STEPS.findIndex(({ id }) => id === step);
  return (
    <>
      <p className="mt-5 mb-8 max-w-prose text-lg text-evergreen/85">
        {done === 0
          ? "Six short questions tell us where you are now and where you want to go. Skip any you don’t want to answer."
          : `Your answers so far are saved. ${STEPS.length - done} of ${STEPS.length} questions left.`}
      </p>
      <Link href={`/onboarding/${step}`} className={buttonStyle()}>
        {done === 0 ? "Tell us about you" : "Continue"}
      </Link>
    </>
  );
}

function Journey({ profile, roadmap }: { profile: Profile; roadmap: Roadmap }) {
  const { studies, goal, place } = profile;
  const now = studies.education_detail ?? labelOf(educationLevels(place.country_code), studies.education_level);
  return (
    <>
      <div className="mt-12 grid gap-x-6 gap-y-3 sm:grid-cols-[minmax(0,14rem)_minmax(3rem,1fr)_minmax(0,20rem)] sm:items-center">
        <p>
          <span className="block text-evergreen/75">Where you are</span>
          <span className="text-xl font-semibold break-words">{now ?? "Not answered yet"}</span>
        </p>
        <span className="flex items-center" aria-hidden="true">
          <span className="size-3 rounded-full border-2 border-bright" />
          <span className="route-line h-0.5 flex-1" />
          <span className="size-3 rounded-full bg-bright" />
        </span>
        <p>
          <span className="block text-evergreen/75">Where you want to be</span>
          <span className="text-2xl font-semibold break-words">
            {goal.goal ?? (goal.goal_undecided ? "Still exploring" : "Not answered yet")}
          </span>
        </p>
      </div>
      <NextStep roadmap={roadmap} />
    </>
  );
}

function NextStep({ roadmap: { career, steps, next_key } }: { roadmap: Roadmap }) {
  if (!career) {
    return (
      <div className="mt-12">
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
  return (
    <section aria-labelledby="next-step" className="mt-12 max-w-2xl rounded-lg bg-mist p-6 sm:p-8">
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
        <Link href="/advice" className={buttonStyle("quiet")}>
          Ask for advice
        </Link>
      </p>
    </section>
  );
}
