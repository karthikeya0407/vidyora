import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { COUNTRIES } from "@/features/onboarding/countries";
import type { Profile } from "@/features/onboarding/profile";
import { GoalStep } from "@/features/onboarding/steps/goal-step";
import { LearningStep } from "@/features/onboarding/steps/learning-step";
import { PlaceStep } from "@/features/onboarding/steps/place-step";
import { SkillsStep } from "@/features/onboarding/steps/skills-step";
import { StudiesStep } from "@/features/onboarding/steps/studies-step";
import { TimeStep } from "@/features/onboarding/steps/time-step";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "About you | VIDYORA" };

type Props = { params: Promise<{ step: string }> };

export default function OnboardingPage({ params }: Props) {
  return (
    <Suspense fallback={<p className="text-lg text-evergreen/75">Opening your answers</p>}>
      <Question params={params} />
    </Suspense>
  );
}

async function Question({ params }: Props) {
  const { step } = await params;
  const profile = await readPrivate<Profile>("/profile");
  const editing = profile.next_step === null;

  switch (step) {
    case "place":
      return <PlaceStep saved={profile.place} editing={editing} countries={COUNTRIES} />;
    case "studies":
      return <StudiesStep saved={profile.studies} editing={editing} country={profile.place.country_code} />;
    case "goal":
      return <GoalStep saved={profile.goal} editing={editing} />;
    case "skills":
      return <SkillsStep saved={profile.skills} editing={editing} />;
    case "learning":
      return <LearningStep saved={profile.learning} editing={editing} />;
    case "time":
      return <TimeStep saved={profile.time} editing={editing} />;
    default:
      notFound();
  }
}
