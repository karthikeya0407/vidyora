import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";
import { Button, buttonStyle } from "@/components/ui/button";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import type { CareerSummary } from "@/features/careers/career";
import {
  count,
  EDUCATION,
  readChoices,
  toQuery,
  type CareerSearch,
  type Choices,
  type JobResults,
} from "@/features/jobs/job";
import { OnetCredit } from "@/features/jobs/onet-credit";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Careers | VIDYORA" };

export default function CareersPage({ searchParams }: { searchParams: Promise<CareerSearch> }) {
  return (
    <>
      <h1 className="type-display text-4xl sm:text-5xl">Explore careers</h1>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening careers</p>}>
        <Results searchParams={searchParams} />
      </Suspense>
    </>
  );
}

async function Results({ searchParams }: { searchParams: Promise<CareerSearch> }) {
  const choices = readChoices(await searchParams);
  const { q, field, education, page } = choices;
  // The checked careers are not sorted into the other list's fields and levels, so those choices leave them out.
  const onlyJobs = Boolean(field || education);
  const [careers, jobs] = await Promise.all([
    onlyJobs ? [] : readPrivate<CareerSummary[]>(`/careers?${new URLSearchParams({ q })}`),
    readPrivate<JobResults>(`/jobs?${toQuery(choices)}`),
  ]);
  const query = toQuery(choices);
  const nothing = careers.length === 0 && jobs.total === 0;
  return (
    <>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Search every field, from health and engineering to farming and the arts. Careers checked for India come first,
        with a full roadmap.
      </p>
      <Form
        key={query}
        action="/careers"
        role="search"
        className="mt-8 grid max-w-4xl items-end gap-x-5 gap-y-4 sm:grid-cols-3"
      >
        <TextField label="Search careers" type="search" name="q" defaultValue={q} maxLength={100} />
        <SelectField
          label="Field"
          name="field"
          defaultValue={field}
          emptyLabel="Every field"
          options={jobs.fields.map(({ name }) => ({ value: name, label: name }))}
        />
        <SelectField
          label="Education it usually needs"
          name="education"
          defaultValue={education}
          emptyLabel="Any education"
          options={Object.entries(EDUCATION).map(([value, { short }]) => ({ value, label: short }))}
        />
        <Button type="submit" className="justify-self-start">
          Search
        </Button>
      </Form>
      <p role="status" className="mt-6 text-lg text-evergreen/75">
        {onlyJobs
          ? `${count(jobs.total, "job", "jobs")} found`
          : `${count(careers.length, "career", "careers")} checked for India and ${count(jobs.total, "other job", "other jobs")}`}
        {q && ` for “${q}”`}
      </p>
      {nothing && (
        <p className="mt-2 max-w-prose text-lg">
          We don’t have this career yet. Try a simpler word,{" "}
          <Link href="/onboarding/goal" className="font-semibold underline underline-offset-4">
            set it as your goal
          </Link>{" "}
          anyway, or{" "}
          <Link href="/careers" className="font-semibold underline underline-offset-4">
            see every career
          </Link>
          .
        </p>
      )}
      {!query && <Fields fields={jobs.fields} />}
      {careers.length > 0 && <Checked careers={careers} />}
      {query && jobs.total > 0 && <Jobs results={jobs} choices={choices} page={page} />}
      <OnetCredit />
    </>
  );
}

function Fields({ fields }: { fields: JobResults["fields"] }) {
  return (
    <section aria-labelledby="fields" className="mt-10 max-w-5xl">
      <h2 id="fields" className="text-2xl font-semibold">
        Browse every job by field
      </h2>
      <ul className="mt-4 grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3">
        {fields.map(({ name, jobs }) => (
          <li key={name}>
            <Link
              href={`/careers?${new URLSearchParams({ field: name })}`}
              className="flex justify-between gap-4 border-b-2 border-evergreen/15 py-3 text-lg font-semibold hover:border-ocean hover:text-ocean"
            >
              {name}
              <span className="font-normal text-evergreen/75">
                {jobs}
                <span className="sr-only"> jobs</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Checked({ careers }: { careers: CareerSummary[] }) {
  const fields = Map.groupBy(careers, ({ field }) => field);
  return (
    <section aria-labelledby="checked" className="mt-12 max-w-4xl">
      <h2 id="checked" className="text-2xl font-semibold">
        Checked for India, with a roadmap
      </h2>
      <div className="mt-2 divide-y-2 divide-evergreen/15">
        {[...fields].map(([field, items]) => (
          <section key={field} aria-label={field} className="grid gap-x-8 gap-y-3 py-7 sm:grid-cols-[14rem_1fr]">
            <h3 className="text-lg text-evergreen/75">{field}</h3>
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
    </section>
  );
}

function Jobs({ results: { jobs, pages }, choices, page }: { results: JobResults; choices: Choices; page: number }) {
  const turn = (to: number) => `/careers?${toQuery({ ...choices, page: to })}`;
  return (
    <section aria-labelledby="jobs" className="mt-12 max-w-4xl">
      <h2 id="jobs" className="text-2xl font-semibold">
        {choices.field || "Other jobs"}
      </h2>
      <p className="mt-1 text-lg text-evergreen/85">
        From a United States list and not checked for India yet. The education shown is what the job usually needs
        there.
      </p>
      <ul className="mt-4 divide-y-2 divide-evergreen/10">
        {jobs.map(({ slug, title, education }) => (
          <li key={slug} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-3">
            <Link href={`/jobs/${slug}`} className="text-lg font-semibold underline-offset-4 hover:underline">
              {title}
            </Link>
            {education && <span className="text-evergreen/75">{EDUCATION[education].short}</span>}
          </li>
        ))}
      </ul>
      {pages > 1 && (
        <nav aria-label="Pages of jobs" className="mt-6 flex flex-wrap items-center gap-4 text-lg">
          {page > 1 && (
            <Link href={turn(page - 1)} className={buttonStyle("quiet")}>
              Back
            </Link>
          )}
          <span>
            Page {page} of {pages}
          </span>
          {page < pages && (
            <Link href={turn(page + 1)} className={buttonStyle("quiet")}>
              Next
            </Link>
          )}
        </nav>
      )}
    </section>
  );
}
