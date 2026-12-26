import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import {
  BUDGETS,
  DAYS,
  educationLevels,
  KNOWLEDGE,
  labelOf,
  LEARNING_STYLES,
  MINUTES,
  SKILL_LEVELS,
  STUDY_TIMES,
} from "@/features/onboarding/choices";
import { countryName } from "@/features/onboarding/countries";
import { STEPS, type Profile, type Step } from "@/features/onboarding/profile";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Your profile | VIDYORA" };

export default function ProfilePage() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">Your profile</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Other students can’t see this. Change anything, whenever your situation changes.
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening your profile</p>}>
        <Answers />
      </Suspense>
    </>
  );
}

function rows(profile: Profile): Record<Step, [string, string | null][]> {
  const { place, studies, goal, skills, learning, time } = profile;
  const list = (items: (string | null)[]) => items.join(", ") || null;
  const minutes = labelOf(MINUTES, time.daily_minutes);
  return {
    place: [
      ["Country", countryName(place.country_code)],
      ["State or region", place.region],
      ["Town or city", place.city],
    ],
    studies: [
      ["Level", labelOf(educationLevels(place.country_code), studies.education_level)],
      ["Details", studies.education_detail],
      ["Stream or field", studies.stream],
      ["Subjects", list(studies.subjects)],
    ],
    goal: [
      ["I want to become", goal.goal_undecided ? "Not sure yet" : goal.goal],
      ["What draws you to it", goal.goal_reason],
      ["What you know already", labelOf(KNOWLEDGE, goal.goal_knowledge)],
      ["Also considering", list(goal.other_goals)],
      ["Interests", list(goal.interests)],
    ],
    skills: [
      ["Skills", list(skills.skills.map(({ label, level }) => `${label} (${labelOf(SKILL_LEVELS, level)?.toLowerCase()})`))],
      ["Comes easily", list(skills.strengths)],
      ["Finds hard", list(skills.difficulties)],
    ],
    learning: [
      ["Language", learning.language],
      ["What helps", list(learning.learning_styles.map((style) => labelOf(LEARNING_STYLES, style)))],
      ["Budget", labelOf(BUDGETS, learning.budget)],
    ],
    time: [
      ["Study days", list(time.study_days.map((day) => labelOf(DAYS, day)))],
      ["Time on each day", minutes ?? (time.daily_minutes ? `${time.daily_minutes} minutes` : null)],
      ["Best time", labelOf(STUDY_TIMES, time.study_time)],
    ],
  };
}

async function Answers() {
  const profile = await readPrivate<Profile>("/profile");
  const answers = rows(profile);
  return (
    <div className="mt-8 grid items-start gap-4 xl:grid-cols-2">
      {STEPS.map(({ id, name }) => {
        const given = answers[id].filter(([, answer]) => answer);
        return (
          <section key={id} aria-labelledby={`${id}-heading`} className="panel p-5 sm:p-6">
            <div className="flex items-baseline justify-between gap-6">
              <h2 id={`${id}-heading`} className="text-2xl font-semibold">
                {name}
              </h2>
              <Link
                href={`/onboarding/${id}`}
                aria-label={`${given.length ? "Change" : "Add"} ${name.toLowerCase()}`}
                className="py-2 text-lg font-semibold underline underline-offset-4"
              >
                {given.length ? "Change" : "Add"}
              </Link>
            </div>
            {given.length ? (
              <dl className="mt-3 grid gap-x-8 gap-y-2 text-lg sm:grid-cols-[11rem_1fr]">
                {given.map(([question, answer]) => (
                  <div key={question} className="contents">
                    <dt className="text-evergreen/75">{question}</dt>
                    <dd className="mb-2 min-w-0 break-words sm:mb-0">{answer}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="mt-2 text-lg text-evergreen/75">Not answered yet</p>
            )}
          </section>
        );
      })}
    </div>
  );
}
