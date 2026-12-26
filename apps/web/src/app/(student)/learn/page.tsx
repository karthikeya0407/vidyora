import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";
import { Button, buttonStyle } from "@/components/ui/button";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import type { CareerSummary } from "@/features/careers/career";
import { day } from "@/features/careers/sources";
import { KINDS, readChoices, toQuery, type Kind, type LearnSearch, type Resource } from "@/features/library/resource";
import { ResourceLink } from "@/features/library/resource-link";
import { SaveButton } from "@/features/library/save-button";
import type { Roadmap } from "@/features/roadmap/roadmap";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Learn | VIDYORA" };

export default function LearnPage({ searchParams }: { searchParams: Promise<LearnSearch> }) {
  return (
    <>
      <h1 className="type-display text-4xl sm:text-5xl">Learn</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Free books, courses and practice papers for each career. The links open on the publishers’ own websites.
      </p>
      <p className="mt-6">
        <Link href="/learn/pdfs" className={buttonStyle("quiet")}>
          Your PDFs
        </Link>
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening the library</p>}>
        <Library searchParams={searchParams} />
      </Suspense>
    </>
  );
}

async function Library({ searchParams }: { searchParams: Promise<LearnSearch> }) {
  const [search, careers, roadmap] = await Promise.all([
    searchParams,
    readPrivate<CareerSummary[]>("/careers"),
    readPrivate<Roadmap>("/roadmap"),
  ]);
  const slugs = careers.map(({ slug }) => slug);
  const choices = readChoices(search, slugs, roadmap.career?.slug ?? null);
  const query = toQuery(choices);
  const resources = await readPrivate<Resource[]>(`/library?${query}`);
  const kinds = Map.groupBy(resources, ({ kind }) => kind);
  const career = careers.find(({ slug }) => slug === choices.career);
  return (
    <>
      <Form key={query} action="/learn" role="search" className="mt-8 grid max-w-4xl items-end gap-x-5 gap-y-4 sm:grid-cols-3">
        <TextField label="Search the library" type="search" name="q" defaultValue={choices.q} maxLength={100} />
        <SelectField
          label="Career"
          name="career"
          defaultValue={choices.career}
          emptyLabel="Every career"
          options={careers.map(({ slug, title }) => ({ value: slug, label: title }))}
        />
        <SelectField
          label="Type"
          name="kind"
          defaultValue={choices.kind}
          emptyLabel="Every type"
          options={Object.entries(KINDS).map(([value, label]) => ({ value, label }))}
        />
        <label className="flex min-h-12 items-center gap-3 text-lg">
          <input type="checkbox" name="saved" value="yes" defaultChecked={choices.saved} className="size-6 accent-ocean" />
          Only what I’ve saved
        </label>
        <Button type="submit" className="justify-self-start">
          Show
        </Button>
      </Form>

      <p role="status" className="mt-8 text-lg">
        {resources.length} {resources.length === 1 ? "resource" : "resources"}
        {career && ` for ${career.title}`}
      </p>
      {resources.length === 0 && (
        <p className="mt-2 max-w-prose text-lg">
          {choices.saved ? "Nothing you’ve saved matches these choices. " : "Nothing in the library matches these choices. "}
          <Link href="/learn?career=" className="font-semibold underline underline-offset-4">
            See the whole library
          </Link>
        </p>
      )}
      <div className="mt-4 max-w-4xl divide-y-2 divide-evergreen/15">
        {(Object.keys(KINDS) as Kind[]).map((kind) => {
          const items = kinds.get(kind);
          return (
            items && (
              <section key={kind} aria-labelledby={kind} className="grid gap-x-8 gap-y-4 py-8 sm:grid-cols-[14rem_1fr]">
                <h2 id={kind} className="text-xl font-semibold">
                  {KINDS[kind]}
                </h2>
                <ul className="space-y-9">
                  {items.map((resource) => (
                    <li key={resource.id} className="max-w-prose text-lg">
                      <ResourceLink resource={resource} />
                      <p className="mt-2">{resource.about}</p>
                      {resource.note && <p className="mt-1 text-evergreen/85">{resource.note}</p>}
                      <p className="mt-1 text-base text-evergreen/75">Link checked on {day(resource.checked_on)}</p>
                      <SaveButton id={resource.id} title={resource.title} saved={resource.saved} />
                    </li>
                  ))}
                </ul>
              </section>
            )
          );
        })}
      </div>
    </>
  );
}
