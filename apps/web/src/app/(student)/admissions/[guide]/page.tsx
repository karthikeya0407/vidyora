import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense, type ReactNode } from "react";
import { rupees, type Admissions } from "@/features/admissions/guide";
import { day } from "@/features/careers/sources";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ guide: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readGuide(params: Params) {
  const { guide: id } = await params;
  const { guides } = await readPrivate<Admissions>("/admissions");
  return guides.find((one) => one.id === id) ?? notFound();
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readGuide(params)).title} | VIDYORA` };
}

const link = "inline-block min-h-11 py-2 font-semibold underline underline-offset-4";
const list = "list-disc space-y-2 pl-6 text-lg marker:text-bright";

export default function GuidePage({ params }: { params: Params }) {
  return (
    <div className="max-w-4xl">
      <Link href="/admissions" className="text-lg font-semibold underline underline-offset-4">
        All admissions
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the guide</p>}>
        <Details params={params} />
      </Suspense>
    </div>
  );
}

async function Details({ params }: { params: Params }) {
  const guide = await readGuide(params);
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">{guide.title}</h1>
      <p className="mt-3 text-lg text-evergreen/85">
        Run by {guide.run_by}
        {guide.run_by !== guide.full_name && ` (${guide.full_name})`}
      </p>
      <div className="mt-6 space-y-4">
        <Part id="seats" title="Which seats">
          <p className="text-lg">{guide.gives}</p>
          <p className="mt-3 text-lg">
            <strong className="font-semibold">What decides:</strong> {guide.based_on}
          </p>
          {guide.note && <p className="mt-3 text-lg">{guide.note}</p>}
          <p className="mt-2 text-lg">
            <Outside href={guide.website}>Official website</Outside>
          </p>
        </Part>
        <Part id="steps" title="The steps, in order">
          <ol className="list-decimal space-y-2 pl-6 text-lg marker:font-semibold">
            {guide.steps.map((step) => (
              <li key={step} className="pl-1">
                {step}
              </li>
            ))}
          </ol>
        </Part>
        <Part id="choices" title="When you get a seat">
          <dl className="space-y-3 text-lg">
            {guide.choices.map(({ name, meaning }) => (
              <div key={name} className="gap-x-6 sm:grid sm:grid-cols-[12rem_1fr]">
                <dt className="font-semibold">{name}</dt>
                <dd>{meaning}</dd>
              </div>
            ))}
          </dl>
        </Part>
        <Part id="lose" title="How students lose a seat">
          <Bullets items={guide.lose} />
        </Part>
        <Part id="fees" title={`Fees in ${guide.year}`}>
          <ul className="divide-y divide-evergreen/10 text-lg">
            {guide.fees.map(({ what, amounts, back }) => (
              <li key={what} className="py-4 first:pt-0 last:pb-0">
                <h3 className="font-semibold">{what}</h3>
                <dl className="mt-1">
                  {amounts.map(({ who, rupees: amount }) => (
                    <div key={who} className="flex justify-between gap-6 sm:max-w-xl">
                      <dt>{who}</dt>
                      <dd className="shrink-0 font-semibold">{rupees(amount)}</dd>
                    </div>
                  ))}
                </dl>
                {back && <p className="mt-1 text-evergreen/75">{back}</p>}
              </li>
            ))}
          </ul>
          <p className="mt-4 text-lg">The college’s own yearly fee is separate. New fees can be different.</p>
        </Part>
        <Part id="papers" title="Papers to keep ready">
          <Bullets items={guide.documents} />
          <p className="mt-3 text-lg">Your official notice has the full list, with the right forms.</p>
        </Part>
        {guide.dates.length > 0 && (
          <Part id="dates" title={`Old dates, from the ${guide.year} admissions`}>
            <p className="text-lg">
              These dates are over. They only show the order and the time of year. Look for the new dates on the
              official website.
            </p>
            <dl className="mt-4 divide-y divide-evergreen/10 border-t border-evergreen/10 text-lg">
              {guide.dates.map(({ what, starts_on, ends_on }) => (
                <div key={what} className="gap-x-6 py-2 sm:grid sm:grid-cols-2">
                  <dt>{what}</dt>
                  <dd className="text-evergreen/75">
                    {day(starts_on)}
                    {ends_on && ` to ${day(ends_on)}`}
                  </dd>
                </div>
              ))}
            </dl>
          </Part>
        )}
        {guide.unknown.length > 0 && (
          <Part id="unknown" title="What we don’t know">
            <Bullets items={guide.unknown} />
          </Part>
        )}
        <Part id="sources" title="Where we read this">
          <ul className="text-lg">
            {guide.sources.map(({ title, url }) => (
              <li key={url}>
                <Outside href={url}>{title}</Outside>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-evergreen/75">Checked on {day(guide.checked_on)}. Rules can change every year.</p>
        </Part>
      </div>
    </>
  );
}

function Part({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className="panel p-5 sm:p-6">
      <h2 id={id} className="mb-3 text-xl font-semibold">
        {title}
      </h2>
      {children}
    </section>
  );
}

const Bullets = ({ items }: { items: string[] }) => (
  <ul className={list}>
    {items.map((item) => (
      <li key={item}>{item}</li>
    ))}
  </ul>
);

const Outside = ({ href, children }: { href: string; children: string }) => (
  <a href={href} target="_blank" rel="noreferrer" className={link}>
    {children}
    <span className="sr-only"> (opens in a new tab)</span>
  </a>
);
