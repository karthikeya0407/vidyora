import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { LogoutButtons } from "@/features/accounts/logout-buttons";
import { educationLevels, labelOf } from "@/features/onboarding/choices";
import { STEPS, type Profile } from "@/features/onboarding/profile";
import { readPrivate } from "@/lib/backend";
import { getCurrentUser } from "@/lib/current-user";

export const metadata: Metadata = { title: "Dashboard | VIDYORA" };

export default function DashboardPage() {
  return (
    <Suspense fallback={<p className="text-lg text-white/75">Opening your dashboard</p>}>
      <Dashboard />
    </Suspense>
  );
}

async function Dashboard() {
  const [user, profile] = await Promise.all([getCurrentUser(), readPrivate<Profile>("/profile")]);
  return (
    <>
      <h1 className="type-display text-4xl break-words sm:text-5xl">Welcome, {user.display_name}</h1>
      {profile.next_step ? <Continue step={profile.next_step} /> : <Journey profile={profile} />}
      <section aria-labelledby="account-heading" className="mt-16 rounded-2xl bg-teal-dark p-6 sm:p-10">
        <h2 id="account-heading" className="text-2xl font-semibold">
          Your account
        </h2>
        <p className="mt-3 mb-7 text-lg break-all">{user.email}</p>
        <LogoutButtons />
      </section>
    </>
  );
}

function Continue({ step }: { step: NonNullable<Profile["next_step"]> }) {
  const done = STEPS.findIndex(({ id }) => id === step);
  return (
    <>
      <p className="mt-5 mb-8 max-w-prose text-lg text-white/85">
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

function Journey({ profile }: { profile: Profile }) {
  const { studies, goal, place } = profile;
  const now = studies.education_detail ?? labelOf(educationLevels(place.country_code), studies.education_level);
  return (
    <>
      <div className="mt-12 grid gap-x-6 gap-y-3 sm:grid-cols-[minmax(0,14rem)_minmax(3rem,1fr)_minmax(0,20rem)] sm:items-center">
        <p>
          <span className="block text-white/75">Where you are</span>
          <span className="text-xl font-semibold break-words">{now ?? "Not answered yet"}</span>
        </p>
        <span className="flex items-center" aria-hidden="true">
          <span className="size-3 rounded-full border-2 border-bright" />
          <span className="route-line h-0.5 flex-1" />
          <span className="size-3 rounded-full bg-bright" />
        </span>
        <p>
          <span className="block text-white/75">Where you want to be</span>
          <span className="text-2xl font-semibold break-words">
            {goal.goal ?? (goal.goal_undecided ? "Still exploring" : "Not answered yet")}
          </span>
        </p>
      </div>
      <p className="mt-10 max-w-prose text-lg text-white/85">
        The steps between these two points are the next part of VIDYORA to be built. Until then, you can{" "}
        <Link href="/profile" className="font-semibold underline underline-offset-4">
          check your profile
        </Link>
        .
      </p>
    </>
  );
}
