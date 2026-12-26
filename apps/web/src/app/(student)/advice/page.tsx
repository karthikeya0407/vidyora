import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import type { Advice, AdviceEntry } from "@/features/advice/advice";
import { AskForm } from "@/features/advice/ask-form";
import { TurnOff, TurnOn } from "@/features/advice/permission-buttons";
import { SourceLink } from "@/features/careers/sources";
import { countryName } from "@/features/onboarding/countries";
import type { Roadmap } from "@/features/roadmap/roadmap";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Ask for advice | VIDYORA" };

type Search = Promise<{ step?: string | string[] }>;

export default function AdvicePage({ searchParams }: { searchParams: Search }) {
  return (
    <div className="max-w-3xl">
      <h1 className="type-display text-4xl sm:text-5xl">Ask for advice</h1>
      <Suspense fallback={<p className="mt-6 text-lg text-evergreen/75">Opening your advice</p>}>
        <YourAdvice searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function YourAdvice({ searchParams }: { searchParams: Search }) {
  const [advice, roadmap, { step }] = await Promise.all([
    readPrivate<Advice>("/advice"),
    readPrivate<Roadmap>("/roadmap"),
    searchParams,
  ]);
  const { agreed, available, company, entries, practice } = advice;
  const asked = roadmap.steps.find(({ key }) => key === step);
  const next = roadmap.steps.find(({ key }) => key === roadmap.next_key);
  return (
    <>
      <p className="mt-4 text-lg text-evergreen/85">
        An AI explains your roadmap in simple words and helps you fit it to your subjects and free time. It is not a
        person, and it can be wrong. The facts with an official source are the ones to trust.
      </p>
      {practice && (
        <p className="mt-6 rounded-lg border-2 border-dashed border-evergreen/75 p-4 text-lg">
          <strong>Practice mode.</strong> The real AI is not connected yet. Answers are samples, and nothing you type
          leaves VIDYORA.
        </p>
      )}

      {!available ? (
        <p className="mt-8 text-xl font-semibold">AI advice is not available right now. Your roadmap still works.</p>
      ) : !agreed ? (
        <section aria-labelledby="before" className="mt-8 rounded-lg bg-mist p-6">
          <h2 id="before" className="text-2xl font-semibold">
            Before you start
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-6 text-lg">
            <li>
              With the real AI, your question goes to {company}, the company that runs it, together with the details
              below and your last few questions and answers.
            </li>
            <li>We never add your name, email, age, city or school from your account.</li>
            <li>{company} does not normally train its AI on this, and normally deletes it within 30 days.</li>
            <li>VIDYORA keeps your questions and answers until you turn this off or delete your account.</li>
          </ul>
          <TurnOn />
        </section>
      ) : !roadmap.career ? (
        <div className="mt-8">
          <p className="mb-6 text-lg">Advice is about the steps on your roadmap, so choose a career that has one first.</p>
          <Link href="/careers" className={buttonStyle()}>
            Explore careers
          </Link>
        </div>
      ) : (
        <AskForm
          key={asked?.key}
          start={asked ? `Explain this step to me in simple words: ${asked.heading}` : ""}
          ideas={[
            next ? "Explain my next step in simple words" : "What should I find out next?",
            "Make a weekly plan that fits my study time",
            "How can I get better at what I find difficult?",
          ]}
          left={advice.left_today}
          aDay={advice.questions_a_day}
        />
      )}

      {entries.length > 0 && (
        <section aria-labelledby="answers" className="mt-14">
          <h2 id="answers" className="text-2xl font-semibold">
            Your answers
          </h2>
          <ol>
            {entries.map((entry) => (
              <Answer key={entry.id} entry={entry} />
            ))}
          </ol>
        </section>
      )}

      {available && (
        <details className="mt-10 rounded-lg bg-mist p-6 text-lg">
          <summary className="cursor-pointer text-xl font-semibold">What the AI is told about you</summary>
          <dl className="mt-4 space-y-3">
            {advice.about_you.map(({ label, value }) => (
              <div key={label}>
                <dt className="font-semibold">{label}</dt>
                <dd className="break-words">{label === "Country" ? countryName(value) : value}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-4">
            This comes from your roadmap and{" "}
            <Link href="/profile" className="underline underline-offset-4">
              your profile
            </Link>
            , where you can change or remove it.
          </p>
        </details>
      )}

      <aside aria-labelledby="help" className="mt-10 text-lg">
        <h2 id="help" className="text-xl font-semibold">
          Feeling very low or unsafe?
        </h2>
        <p className="mt-1">
          Please talk to someone you trust now. In India, call{" "}
          <a href="tel:14416" className="font-semibold underline underline-offset-4">
            Tele MANAS on 14416
          </a>
          , the government’s free helpline, at any hour. In danger, call{" "}
          <a href="tel:112" className="font-semibold underline underline-offset-4">
            112
          </a>
          . In another country, call your local emergency number.
        </p>
      </aside>
      {agreed && (
        <div className="mt-10">
          <TurnOff />
        </div>
      )}
    </>
  );
}

function Answer({ entry: { question, answer, practice, facts } }: { entry: AdviceEntry }) {
  return (
    <li className="border-b-2 border-evergreen/15 py-8">
      <h3 className="text-xl font-semibold break-words whitespace-pre-line">{question}</h3>
      <p className="mt-4 text-evergreen/75">{practice ? "Practice answer, not from an AI" : "Written by AI, not checked"}</p>
      <p className="mt-1 text-lg break-words whitespace-pre-line">{answer}</p>
      {facts.length > 0 && (
        <div className="mt-5 border-l-2 border-ocean pl-5">
          <h4 className="text-lg font-semibold">The facts this is about</h4>
          {facts.map((fact) => (
            <div key={fact.key} className="mt-3">
              <p className="text-lg">
                {fact.heading}. {fact.detail}
              </p>
              <SourceLink fact={fact} />
            </div>
          ))}
        </div>
      )}
    </li>
  );
}
