import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { buttonStyle } from "@/components/ui/button";
import { SystemStatus } from "@/features/system-status/system-status";

const journeys = [
  { from: "In class 10", goal: "నేను డాక్టర్ అవుతాను", lang: "te", meaning: "I will be a doctor" },
  { from: "First year of a BA", goal: "मैं वकील बनूँगी", lang: "hi", meaning: "I will be a lawyer" },
  { from: "Working in a shop", goal: "I’ll run my own bakery", lang: "en" },
];

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-5 sm:px-10">
      <header className="flex items-center justify-between py-7">
        <BrandLogo />
        <Link href="/login" className="p-2 text-lg font-semibold underline-offset-4 hover:underline">
          Log in
        </Link>
      </header>

      <main>
        <h1 className="type-display pt-10 text-[clamp(2.4rem,5vw,3.6rem)] sm:pt-16">
          <span className="block">Every student has a dream.</span>
          <span className="block">Every dream deserves a roadmap.</span>
        </h1>
        <Link href="/register" className={`mt-9 ${buttonStyle()}`}>
          Create your account
        </Link>

        <ul className="mt-14 space-y-9 sm:mt-20 sm:space-y-7" aria-label="Example journeys">
          {journeys.map((journey) => (
            <li
              key={journey.from}
              className="grid gap-x-6 gap-y-2 sm:grid-cols-[11rem_minmax(3rem,1fr)_22rem] sm:items-center"
            >
              <span className="text-lg text-white/75">{journey.from}</span>
              <span className="flex items-center" aria-hidden="true">
                <span className="size-3 rounded-full border-2 border-bright" />
                <span className="route-line h-0.5 flex-1" />
                <span className="size-3 rounded-full bg-bright" />
              </span>
              <span>
                <span lang={journey.lang} className="block text-2xl font-semibold">
                  {journey.goal}
                </span>
                {journey.meaning && <span className="text-white/75">{journey.meaning}</span>}
              </span>
            </li>
          ))}
        </ul>

        <SystemStatus />
      </main>

      <footer className="py-10 text-white/75">Learn. Build. Evolve.</footer>
    </div>
  );
}
