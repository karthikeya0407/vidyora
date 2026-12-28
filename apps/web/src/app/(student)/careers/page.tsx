import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";
import { Portrait } from "@/components/student/portrait";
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
      <h1 className="type-display text-3xl sm:text-4xl">Explore careers</h1>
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
  const [typed, jobs] = await Promise.all([
    onlyJobs ? [] : readPrivate<CareerSummary[]>(`/careers?${new URLSearchParams({ q })}`),
    readPrivate<JobResults>(`/jobs?${toQuery(choices)}`),
  ]);
  const query = toQuery(choices);
  // The backend fixes small typing mistakes, so the checked careers are searched again with the same fix.
  const searched = jobs.corrected ?? q;
  const careers =
    jobs.corrected && !onlyJobs && typed.length === 0
      ? await readPrivate<CareerSummary[]>(`/careers?${new URLSearchParams({ q: searched })}`)
      : typed;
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
        className="panel mt-6 grid items-end gap-x-5 gap-y-4 p-5 sm:grid-cols-2 sm:p-6 xl:grid-cols-[1fr_1fr_1fr_auto]"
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
        {q && ` for “${searched}”`}
        {jobs.corrected && `. You typed “${q}”.`}
      </p>
      {nothing && jobs.elsewhere > 0 && (
        <p className="mt-2 max-w-prose text-lg">
          Nothing matches the field and education you chose.{" "}
          <Link
            href={`/careers?${new URLSearchParams({ q: searched })}`}
            className="font-semibold underline underline-offset-4"
          >
            Search every field and education
          </Link>
          .
        </p>
      )}
      {nothing && jobs.elsewhere === 0 && (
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
      {careers.length > 0 && (
        <nav aria-label="On this page" className="mt-4 flex flex-wrap gap-2">
          <Jump to="#checked" name="Checked for India" number={careers.length} />
          {query ? (
            jobs.total > 0 && <Jump to="#jobs" name="Other jobs" number={jobs.total} />
          ) : (
            <Jump to="#fields" name="Every field" number={jobs.fields.length} />
          )}
        </nav>
      )}
      {careers.length > 0 && <Checked careers={careers} />}
      {!query && <Fields fields={jobs.fields} />}
      {query && jobs.total > 0 && <Jobs results={jobs} choices={{ ...choices, q: searched }} page={page} />}
      <OnetCredit />
    </>
  );
}

function Jump({ to, name, number }: { to: string; name: string; number: number }) {
  return (
    <a href={to} className="pill text-lg font-semibold">
      {name}
      <span className="font-normal">{number}</span>
    </a>
  );
}

function Fields({ fields }: { fields: JobResults["fields"] }) {
  return (
    <section aria-labelledby="fields" className="mt-10">
      <h2 id="fields" className="scroll-mt-6 text-2xl font-semibold">
        Browse every job by field
      </h2>
      <ul className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {fields.map(({ name, jobs }) => (
          <li key={name}>
            <Link
              href={`/careers?${new URLSearchParams({ field: name })}`}
              className="panel flex h-full items-center gap-4 p-4 text-lg font-semibold hover:border-ocean hover:text-ocean"
            >
              <Portrait field={name} />
              <span className="min-w-0 flex-1">{name}</span>{" "}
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
    <section aria-labelledby="checked" className="mt-8">
      <h2 id="checked" className="scroll-mt-6 text-2xl font-semibold">
        Checked for India, with a roadmap
      </h2>
      <div className="mt-4 space-y-4">
        {[...fields].map(([field, items]) => (
          <details key={field} open className="group panel overflow-clip">
            <summary className="flex min-h-14 cursor-pointer list-none items-center gap-3 px-5 text-lg -outline-offset-3 sm:px-6 [&::-webkit-details-marker]:hidden">
              <h3 className="font-semibold">{field}</h3>
              <span className="text-evergreen/75">{items.length}</span>
              <svg viewBox="0 0 32 32" aria-hidden="true" className="ml-auto size-5 rotate-180 group-open:rotate-0">
                <path d="M6 21 16 11l10 10" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
              </svg>
            </summary>
            <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
              {items.map(({ slug, title, summary }) => (
                <li
                  key={slug}
                  className="relative grid grid-cols-[auto_1fr] items-center gap-x-4 px-5 py-4 hover:bg-mist/60 sm:px-6 md:grid-cols-[auto_15rem_1fr]"
                >
                  <Portrait field={field} career={slug} />
                  <Link
                    href={`/careers/${slug}`}
                    className="text-xl font-semibold after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-3 focus-visible:after:-outline-offset-3 focus-visible:after:outline-bright"
                  >
                    {title}
                  </Link>
                  <p className="text-lg text-evergreen/85 max-md:col-start-2">{summary}</p>
                </li>
              ))}
            </ul>
          </details>
        ))}
      </div>
    </section>
  );
}

function Jobs({ results: { jobs, pages }, choices, page }: { results: JobResults; choices: Choices; page: number }) {
  const turn = (to: number) => `/careers?${toQuery({ ...choices, page: to })}`;
  return (
    <section aria-labelledby="jobs" className="mt-8">
      <h2 id="jobs" className="scroll-mt-6 text-2xl font-semibold">
        {choices.field || "Other jobs"}
      </h2>
      <p className="mt-1 max-w-prose text-lg text-evergreen/85">
        From a United States list and not checked for India yet. The education shown is what the job usually needs
        there.
      </p>
      <ul className="panel mt-4 divide-y divide-evergreen/10 overflow-clip">
        {jobs.map(({ slug, title, field, education, known_as }) => (
          <li
            key={slug}
            className="relative grid grid-cols-[auto_1fr] items-center gap-x-4 px-5 py-3 hover:bg-mist/60 sm:px-6 md:grid-cols-[auto_1fr_auto]"
          >
            <Portrait field={field} />
            <div>
              <Link
                href={`/jobs/${slug}`}
                className="text-lg font-semibold after:absolute after:inset-0 focus-visible:outline-none focus-visible:after:outline-3 focus-visible:after:-outline-offset-3 focus-visible:after:outline-bright"
              >
                {title}
              </Link>
              {known_as && <p className="text-evergreen/85">Also called {known_as}</p>}
            </div>
            {education && <span className="text-evergreen/75 max-md:col-start-2">{EDUCATION[education].short}</span>}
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
