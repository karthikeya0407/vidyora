import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { Portrait } from "@/components/student/portrait";
import type { Career, Fact } from "@/features/careers/career";
import { GoalButton } from "@/features/careers/goal-button";
import { SourceLink, Sources } from "@/features/careers/sources";
import { countryName } from "@/features/onboarding/countries";
import type { Profile } from "@/features/onboarding/profile";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ slug: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readCareer(params: Params) {
  const { slug } = await params;
  if (!/^[a-z-]{1,60}$/.test(slug)) notFound();
  return readPrivate<Career>(`/careers/${slug}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readCareer(params)).title} | VIDYORA` };
}

export default function CareerPage({ params }: { params: Params }) {
  return (
    <div className="max-w-4xl">
      <Link href="/careers" className="text-lg font-semibold underline underline-offset-4">
        All careers
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening this career</p>}>
        <Details params={params} />
      </Suspense>
    </div>
  );
}

async function Details({ params }: { params: Params }) {
  const [career, profile] = await Promise.all([readCareer(params), readPrivate<Profile>("/profile")]);
  const { slug } = career;
  const home = profile.place.country_code;
  const countries = Map.groupBy(career.facts, (fact) => fact.country_code);
  return (
    <>
      <div className="mt-6 flex items-center gap-5">
        <Portrait field={career.field} career={slug} size="large" />
        <div className="min-w-0">
          <h1 className="type-display text-3xl break-words sm:text-4xl">{career.title}</h1>
          <p className="mt-2 text-lg text-evergreen/75">{career.field}</p>
        </div>
      </div>
      <p className="mt-5 text-xl text-evergreen/85">{career.summary}</p>
      <GoalButton address={`/careers/${slug}/goal`} title={career.title} currentGoal={profile.goal.goal} />

      <section aria-labelledby="tasks" className="panel mt-8 p-5 sm:p-7">
        <h2 id="tasks" className="text-2xl font-semibold">
          What the work is like
        </h2>
        <ul className="mt-4 list-disc space-y-2 pl-6 text-lg marker:text-bright">
          {career.tasks.map((task) => (
            <li key={task}>{task}</li>
          ))}
        </ul>
        <p className="mt-4 text-evergreen/75">A general description by VIDYORA. Each workplace is different.</p>
      </section>

      {[...countries].map(([code, facts]) => (
        <section key={code} aria-labelledby={`route-${code}`} className="panel mt-4 p-5 sm:p-7">
          <h2 id={`route-${code}`} className="text-2xl font-semibold">
            How to get there in {countryName(code)}
          </h2>
          {home && home !== code && (
            <p className="mt-2 text-lg">
              These rules are for {countryName(code)}. We haven’t checked the rules for {countryName(home)} yet.
            </p>
          )}
          <ol className="mt-6">
            {facts.map((fact) => (
              <Step key={fact.key} fact={fact} />
            ))}
          </ol>
          <Sources facts={facts} />
        </section>
      ))}

      <section aria-labelledby="unknown" className="panel mt-4 p-5 sm:p-7">
        <h2 id="unknown" className="text-2xl font-semibold">
          What we haven’t confirmed yet
        </h2>
        <ul className="mt-4 list-disc space-y-2 pl-6 text-lg">
          {career.not_confirmed.map((gap) => (
            <li key={gap}>{gap}</li>
          ))}
        </ul>
        <p className="mt-4 text-evergreen/85">Rules change each year. Check the official source before you apply or pay.</p>
      </section>
    </>
  );
}

function Step({ fact }: { fact: Fact }) {
  return (
    <li className="relative border-l-2 border-ocean pb-9 pl-7 last:border-transparent">
      <span aria-hidden="true" className="absolute top-2 -left-[7px] size-3 rounded-full bg-bright" />
      <h3 className="text-xl font-semibold">{fact.heading}</h3>
      <p className="mt-1 text-lg text-evergreen/85">{fact.detail}</p>
      <SourceLink fact={fact} />
    </li>
  );
}
