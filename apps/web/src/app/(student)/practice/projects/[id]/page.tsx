import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { sizeText, type ProjectPage } from "@/features/projects/project";
import { Workspace } from "@/features/projects/workspace";
import { readPrivate } from "@/lib/backend";

type Params = Promise<{ id: string }>;

// Read for the title and again for the page. Next.js asks the backend only once.
async function readProject(params: Params) {
  return readPrivate<ProjectPage>(`/projects/${encodeURIComponent((await params).id)}`);
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  return { title: `${(await readProject(params)).project.title} | VIDYORA` };
}

export default function Page({ params }: { params: Params }) {
  return (
    <>
      <Link href="/practice/projects" className="text-lg font-semibold underline underline-offset-4">
        All projects
      </Link>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the project</p>}>
        <Project params={params} />
      </Suspense>
    </>
  );
}

async function Project({ params }: { params: Params }) {
  const { id } = await params;
  const page = await readProject(params);
  const { title, summary, careful, need, learn, checks } = page.project;
  return (
    <>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">{title}</h1>
      <p className="mt-4 max-w-prose text-lg">{summary}</p>
      <p className="mt-1 text-lg text-evergreen/85">{sizeText(page.project)}</p>
      <div className="mt-6 grid items-start gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <div className="panel space-y-6 p-5 text-lg sm:p-6">
          {careful && (
            <section aria-labelledby="careful" className="rounded-lg bg-slate p-4 text-white">
              <h2 id="careful" className="font-semibold">
                Be careful
              </h2>
              <p className="mt-1">{careful}</p>
            </section>
          )}
          <List id="need" title="What you need" items={need} />
          <List id="learn" title="What you practise" items={learn} />
          <List id="checks" title="It is good when" items={checks} />
        </div>
        <Workspace key={id} page={page} />
      </div>
    </>
  );
}

function List({ id, title, items }: { id: string; title: string; items: string[] }) {
  return (
    <section aria-labelledby={id}>
      <h2 id={id} className="text-xl font-semibold">
        {title}
      </h2>
      <ul className="mt-2 list-disc space-y-1 pl-6">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}
