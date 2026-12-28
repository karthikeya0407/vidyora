import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Portrait } from "@/components/student/portrait";
import { buttonStyle } from "@/components/ui/button";
import { SourceLink } from "@/features/careers/sources";
import { type Resource } from "@/features/library/resource";
import { ResourceLink } from "@/features/library/resource-link";
import { countryName } from "@/features/onboarding/countries";
import type { Profile } from "@/features/onboarding/profile";
import { count, type Roadmap, type RoadmapStep } from "@/features/roadmap/roadmap";
import { StepChoice } from "@/features/roadmap/step-choice";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Your roadmap | VIDYORA" };

export default function RoadmapPage() {
  return (
    <div className="max-w-4xl">
      <Suspense fallback={<p className="text-lg text-evergreen/75">Opening your roadmap</p>}>
        <YourRoadmap />
      </Suspense>
    </div>
  );
}

async function YourRoadmap() {
  const [roadmap, profile] = await Promise.all([
    readPrivate<Roadmap>("/roadmap"),
    readPrivate<Profile>("/profile"),
  ]);
  const { goal, career, steps, next_key, not_confirmed } = roadmap;
  if (!career) return <NoSteps goal={goal} />;
  const resources = await readPrivate<Resource[]>(`/library?${new URLSearchParams({ career: career.slug })}`);

  const country = steps[0]?.country_code;
  const home = profile.place.country_code;
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">Your roadmap</h1>
      <div className="mt-6 flex items-center gap-5">
        <Portrait field={career.field} career={career.slug} size="large" />
        <div className="min-w-0">
          <p className="text-2xl font-semibold break-words">{goal}</p>
          <p role="status" className="mt-1 text-xl">
            {count(steps).text}
          </p>
        </div>
      </div>
      <p className="mt-5 text-lg text-evergreen/85">
        Mark what you’ve done, in any order. If a step isn’t part of your way there, choose “Not for me”.
      </p>
      {country && home !== country && (
        <p className="mt-2 text-lg">
          These steps are for {countryName(country)}.
          {home && ` We haven’t checked the rules for ${countryName(home)} yet.`}
        </p>
      )}

      <ol className="panel mt-6 p-5 pl-7 sm:p-7 sm:pl-9">
        {steps.map((step) => (
          <Step
            key={step.key}
            slug={career.slug}
            step={step}
            isNext={step.key === next_key}
            resources={resources.filter(({ steps }) => steps.includes(`${career.slug}/${step.key}`))}
          />
        ))}
      </ol>
      {!next_key && (
        <p className="my-6 text-xl font-semibold">
          You’ve been through every step we’ve confirmed. The list below is what to find out next.
        </p>
      )}

      <section aria-labelledby="unknown" className="panel mt-4 p-5 sm:p-7">
        <h2 id="unknown" className="text-2xl font-semibold">
          Not on your roadmap yet
        </h2>
        <p className="mt-2 text-lg text-evergreen/85">We haven’t confirmed these from an official source, so check them yourself.</p>
        <ul className="mt-4 list-disc space-y-2 pl-6 text-lg">
          {not_confirmed.map((gap) => (
            <li key={gap}>{gap}</li>
          ))}
        </ul>
      </section>
      <p className="mt-8 flex flex-wrap gap-x-8 gap-y-3 text-lg font-semibold">
        <Link href={`/careers/${career.slug}`} className="underline underline-offset-4">
          More about this career
        </Link>
        <Link href="/practice/projects" className="underline underline-offset-4">
          Projects for this goal
        </Link>
        <Link href="/careers" className="underline underline-offset-4">
          Choose another goal
        </Link>
      </p>
    </>
  );
}

type StepProps = { slug: string; step: RoadmapStep; isNext: boolean; resources: Resource[] };

function Step({ slug, step, isNext, resources }: StepProps) {
  const { key, heading, detail, progress } = step;
  const aside = progress === "not_for_me";
  return (
    <li className="relative border-l-2 border-ocean pb-10 pl-7 last:border-transparent">
      <span
        aria-hidden="true"
        className={`absolute top-1.5 -left-[9px] size-4 rounded-full border-2 ${
          progress === "done" ? "border-bright bg-bright" : aside ? "border-slate bg-white" : "border-bright bg-white"
        }`}
      />
      {isNext && <p className="font-semibold">Your next step</p>}
      <h2 className={`font-semibold ${isNext ? "text-3xl" : "text-xl"} ${aside ? "text-evergreen/75" : ""}`}>{heading}</h2>
      {!aside && (
        <>
          <p className="mt-1 text-lg text-evergreen/85">{detail}</p>
          <SourceLink fact={step} />
          {resources.length > 0 && (
            <details open={isNext} className="mt-4 rounded-lg bg-mist px-5 py-3">
              <summary className="min-h-8 cursor-pointer text-lg font-semibold">
                Free study resources ({resources.length})<span className="sr-only">: {heading}</span>
              </summary>
              <ul className="space-y-4 pt-3 pb-2">
                {resources.map((resource) => (
                  <li key={resource.id} className="text-lg">
                    <ResourceLink resource={resource} />
                    <p className="text-evergreen/85">{resource.about}</p>
                    {resource.note && <p className="text-evergreen/75">{resource.note}</p>}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </>
      )}
      <StepChoice slug={slug} step={key} heading={heading} saved={progress} />
      {!aside && (
        <Link href={`/chat?step=${key}`} className="mt-3 inline-block py-2 text-lg underline underline-offset-4">
          Explain this step<span className="sr-only">: {heading}</span>
        </Link>
      )}
    </li>
  );
}

function NoSteps({ goal }: { goal: string | null }) {
  return (
    <>
      <h1 className="type-display text-3xl break-words sm:text-4xl">
        {goal ? `No roadmap for ${goal} yet` : "Your roadmap starts with a goal"}
      </h1>
      <p className="mt-4 mb-8 text-lg text-evergreen/85">
        {goal
          ? "We don’t have checked steps for this career yet, and we won’t guess them. Your goal stays saved."
          : "Choose a career and we’ll show the steps that lead to it. You can change your mind at any time."}
      </p>
      <Link href="/careers" className={buttonStyle()}>
        {goal ? "See careers with steps" : "Explore careers"}
      </Link>
    </>
  );
}
