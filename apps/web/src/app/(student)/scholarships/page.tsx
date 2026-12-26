import type { Metadata } from "next";
import { Suspense } from "react";
import { INDIAN_STATES } from "@/features/onboarding/choices";
import type { Profile } from "@/features/onboarding/profile";
import { ScholarshipFinder } from "@/features/scholarships/finder";
import type { Scholarship } from "@/features/scholarships/scholarship";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Scholarships | VIDYORA" };

export default function ScholarshipsPage() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">Scholarships</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Money for your studies, for students from India. VIDYORA cannot promise that you will get one. Dates and rules
        can change, so check the official website before you apply. Never pay an agent or share an OTP.
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening the scholarships</p>}>
        <Finder />
      </Suspense>
    </>
  );
}

async function Finder() {
  const [{ today, scholarships }, { place, studies }] = await Promise.all([
    readPrivate<{ today: string; scholarships: Scholarship[] }>("/scholarships"),
    readPrivate<Profile>("/profile"),
  ]);
  const level = studies.education_level;
  const state = place.region;
  return (
    <ScholarshipFinder
      scholarships={scholarships}
      today={today}
      level={level && level !== "other" ? level : ""}
      state={state && INDIAN_STATES.includes(state) ? state : ""}
    />
  );
}
