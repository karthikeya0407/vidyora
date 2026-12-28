import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { groups, sizeText, type ListedProject, type ProjectsPage } from "@/features/projects/project";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Projects | VIDYORA" };

export default function Page() {
  return (
    <>
      <Link href="/practice" className="text-lg font-semibold underline underline-offset-4">
        All practice
      </Link>
      <h1 className="type-display mt-6 text-3xl sm:text-4xl">Projects</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Make something real, one step at a time, and add it to your resume. Most things you need are free or already at
        home. We wrote the projects ourselves, and the hours are our guess.
      </p>
      <Suspense fallback={<p className="mt-8 text-lg text-evergreen/75">Opening the projects</p>}>
        <Projects />
      </Suspense>
    </>
  );
}

async function Projects() {
  const { goal, projects } = await readPrivate<ProjectsPage>("/projects");
  const { started, forGoal, others, finished } = groups(projects);
  return (
    <div className="mt-6 space-y-4">
      <Group id="started" title="You started" projects={started} />
      <Group id="goal" title={`For your goal: ${goal}`} projects={forGoal} />
      <Group id="finished" title="You finished" projects={finished} />
      <Group id="others" title={goal ? "Other projects" : "All projects"} projects={others}>
        {!goal && (
          <p className="mt-1 text-lg">
            <Link href="/careers" className="font-semibold underline underline-offset-4">
              Choose a career
            </Link>{" "}
            as your goal to see the projects for it first.
          </p>
        )}
      </Group>
    </div>
  );
}

type GroupProps = { id: string; title: string; projects: ListedProject[]; children?: React.ReactNode };

function Group({ id, title, projects, children }: GroupProps) {
  if (projects.length === 0) return null;
  return (
    <section aria-labelledby={id} className="panel overflow-clip">
      <div className="px-5 py-4 sm:px-6">
        <h2 id={id} className="text-xl font-semibold">
          {title}
        </h2>
        {children}
      </div>
      <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
        {projects.map((project) => (
          <li key={project.id} className="flex flex-wrap items-center gap-x-8 gap-y-1 px-5 py-4 text-lg sm:px-6">
            <div className="min-w-0 grow basis-80">
              <Link href={`/practice/projects/${project.id}`} className="font-semibold underline underline-offset-4">
                {project.title}
              </Link>
              <p className="max-w-prose text-evergreen/85">{project.summary}</p>
            </div>
            <p className="text-evergreen/75 sm:w-48">
              {project.finished_at
                ? "Finished"
                : project.steps_done !== null
                  ? `${project.steps_done} of ${project.steps} steps done`
                  : sizeText(project)}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
