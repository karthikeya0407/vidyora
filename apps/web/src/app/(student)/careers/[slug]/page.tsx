import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { STATUS_NAMES, type Career, type Fact } from "@/features/careers/career";
import { GoalButton } from "@/features/careers/goal-button";
import { countryName } from "@/features/onboarding/countries";
import type { Profile } from "@/features/onboarding/profile";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Career | VIDYORA" };

type Params = Promise<{ slug: string }>;

export default function CareerPage({ params }: { params: Params }) {
  return (
    <div className="max-w-3xl">
      <Link href="/careers" className="text-lg font-semibold underline underline-offset-4">
        All careers
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-white/75">Opening this career</p>}>
        <Details params={params} />
      </Suspense>
    </div>
  );
}

async function Details({ params }: { params: Params }) {
  const { slug } = await params;
  if (!/^[a-z-]{1,60}$/.test(slug)) notFound();
  const [career, profile] = await Promise.all([
    readPrivate<Career>(`/careers/${slug}`),
    readPrivate<Profile>("/profile"),
  ]);
  const home = profile.place.country_code;
  const countries = Map.groupBy(career.facts, (fact) => fact.country_code);
  return (
    <>
      <h1 className="type-display mt-6 text-4xl sm:text-5xl">{career.title}</h1>
      <p className="mt-4 text-xl text-white/85">{career.summary}</p>
      <GoalButton slug={slug} title={career.title} currentGoal={profile.goal.goal} />

      <section aria-labelledby="tasks" className="mt-14">
        <h2 id="tasks" className="text-2xl font-semibold">
          What the work is like
        </h2>
        <ul className="mt-4 list-disc space-y-2 pl-6 text-lg marker:text-bright">
          {career.tasks.map((task) => (
            <li key={task}>{task}</li>
          ))}
        </ul>
        <p className="mt-4 text-white/75">A general description by VIDYORA. Each workplace is different.</p>
      </section>

      {[...countries].map(([code, facts]) => (
        <section key={code} aria-labelledby={`route-${code}`} className="mt-14">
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
              <Step key={fact.heading} fact={fact} />
            ))}
          </ol>
          <Sources facts={facts} />
        </section>
      ))}

      <section aria-labelledby="unknown" className="mt-10 rounded-lg bg-teal-dark p-6">
        <h2 id="unknown" className="text-2xl font-semibold">
          What we haven’t confirmed yet
        </h2>
        <ul className="mt-4 list-disc space-y-2 pl-6 text-lg">
          {career.not_confirmed.map((gap) => (
            <li key={gap}>{gap}</li>
          ))}
        </ul>
        <p className="mt-4 text-white/85">Rules change each year. Check the official source before you apply or pay.</p>
      </section>
    </>
  );
}

function Step({ fact: { heading, detail, status, source } }: { fact: Fact }) {
  return (
    <li className="relative border-l-2 border-ocean pb-9 pl-7 last:border-transparent">
      <span aria-hidden="true" className="absolute top-2 -left-[7px] size-3 rounded-full bg-bright" />
      <h3 className="text-xl font-semibold">{heading}</h3>
      <p className="mt-1 text-lg text-white/85">{detail}</p>
      <p className="mt-2 text-white/75">
        {STATUS_NAMES[status]}
        {source && (
          <>
            :{" "}
            <a href={source.url} target="_blank" rel="noreferrer" className="underline underline-offset-4 hover:text-white">
              {source.publisher}
              <span className="sr-only"> (opens in a new tab)</span>
            </a>
          </>
        )}
      </p>
    </li>
  );
}

/** Each source once, with how old it is and when we last read it. */
function Sources({ facts }: { facts: Fact[] }) {
  const sources = new Map(facts.flatMap(({ source }) => (source ? [[source.url, source]] : [])));
  return (
    <>
      <h3 className="text-xl font-semibold">Where these facts come from</h3>
      <ul className="mt-2 space-y-2 text-white/85">
        {[...sources.values()].map(({ url, publisher, title, dated, checked_on }) => (
          <li key={url}>
            {publisher}: {title}. {dated ? `Dated ${dated}` : "The page has no date"}. We read it on {day(checked_on)}.
          </li>
        ))}
      </ul>
    </>
  );
}

const day = (date: string) =>
  new Date(date).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
