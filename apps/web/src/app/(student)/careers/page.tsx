import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import type { CareerSummary } from "@/features/careers/career";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Careers | VIDYORA" };

type Search = Promise<{ q?: string | string[] }>;

export default function CareersPage({ searchParams }: { searchParams: Search }) {
  return (
    <>
      <h1 className="type-display text-4xl sm:text-5xl">Explore careers</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        See what people do each day and what it takes to get there. Every requirement links to its official source.
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening careers</p>}>
        <Results searchParams={searchParams} />
      </Suspense>
    </>
  );
}

async function Results({ searchParams }: { searchParams: Search }) {
  const { q } = await searchParams;
  const query = (typeof q === "string" ? q : "").trim().slice(0, 100);
  const careers = await readPrivate<CareerSummary[]>(`/careers?${new URLSearchParams({ q: query })}`);
  const fields = Map.groupBy(careers, ({ field }) => field);
  return (
    <>
      <Form action="/careers" role="search" className="mt-8 flex max-w-xl flex-wrap items-end gap-3">
        <div className="min-w-56 flex-1">
          <TextField key={query} label="Search careers" type="search" name="q" defaultValue={query} maxLength={100} />
        </div>
        <Button type="submit">Search</Button>
      </Form>
      <p role="status" className="mt-6 text-lg text-evergreen/75">
        {query && `${careers.length} ${careers.length === 1 ? "career" : "careers"} found for “${query}”`}
      </p>
      {careers.length === 0 && (
        <p className="mt-2 max-w-prose text-lg">
          We don’t have this career yet. You can still{" "}
          <Link href="/onboarding/goal" className="font-semibold underline underline-offset-4">
            set it as your goal
          </Link>
          , or{" "}
          <Link href="/careers" className="font-semibold underline underline-offset-4">
            see every career
          </Link>
          .
        </p>
      )}
      <div className="mt-4 max-w-4xl divide-y-2 divide-evergreen/15">
        {[...fields].map(([field, items]) => (
          <section key={field} aria-label={field} className="grid gap-x-8 gap-y-3 py-7 sm:grid-cols-[14rem_1fr]">
            <h2 className="text-lg text-evergreen/75">{field}</h2>
            <ul className="space-y-6">
              {items.map(({ slug, title, summary }) => (
                <li key={slug}>
                  <Link href={`/careers/${slug}`} className="text-2xl font-semibold underline-offset-4 hover:underline">
                    {title}
                  </Link>
                  <p className="mt-1 max-w-prose text-lg text-evergreen/85">{summary}</p>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  );
}
