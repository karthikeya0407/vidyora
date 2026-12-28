import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { day } from "@/features/careers/sources";
import { labelOf, SKILL_LEVELS } from "@/features/onboarding/choices";
import { LEVELS, proof, type Level, type Passport, type Result, type Skill } from "@/features/skills/passport";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Skill Passport | VIDYORA" };

const link = "inline-block min-h-11 py-2 font-semibold underline underline-offset-4";

export default function SkillsPage() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">Skill Passport</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        What you can do, with the proof behind it. Only you can see this. It is not a certificate.
      </p>
      <Link href="/resume" className={`mt-2 text-lg ${link}`}>
        Make your resume
      </Link>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening your passport</p>}>
        <Skills />
      </Suspense>
    </>
  );
}

async function Skills() {
  const { enough_answers, skills, writing, projects, careers, told_us } = await readPrivate<Passport>("/skills");
  return (
    <div className="mt-6 space-y-4 text-lg">
      <Part id="tests" title="Proved by tests">
        <p className="mt-1 max-w-prose text-evergreen/85">
          A level needs {enough_answers} answers and follows your last five tests, so it can go up or down. The levels
          are VIDYORA’s own.
        </p>
        <ul className="mt-3 flex flex-wrap gap-x-8 gap-y-2 text-base">
          {Object.entries(LEVELS).map(([level, { name, about, bars }]) => (
            <li key={level} className="flex items-center gap-2">
              <Bars filled={bars} />
              <span>
                <strong className="font-semibold">{name}:</strong> {about.toLowerCase()}
              </span>
            </li>
          ))}
        </ul>
        <Rows>
          {skills.map((skill) => (
            <SkillRow key={skill.id} skill={skill} />
          ))}
        </Rows>
      </Part>

      <Part id="writing" title="Writing you handed in">
        <p className="mt-1 max-w-prose text-evergreen/85">
          VIDYORA gives no level for writing, because a number of words does not show how good it is.
        </p>
        {writing.length > 0 ? (
          <Rows>
            {writing.map(({ id, name, for_goal, pieces }) => (
              <li key={id} className={row}>
                <div>
                  <h3 className="font-semibold">{name}</h3>
                  {for_goal && <p className="text-evergreen/75">In the exam for your goal</p>}
                </div>
                {pieces.length > 0 ? (
                  <ul className="space-y-1">
                    {pieces.map((piece) => (
                      <li key={piece.id}>
                        <Link href={`/practice/assignments/writings/${piece.id}`} className={link}>
                          {piece.title}
                        </Link>
                        <p className="text-evergreen/75">
                          {day(piece.handed_in_at)}. {piece.words} words, and the task asks for {piece.asked_words[0]}{" "}
                          to {piece.asked_words[1]}.
                        </p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>Nothing handed in yet.</p>
                )}
              </li>
            ))}
          </Rows>
        ) : (
          <p className="mt-3">Nothing handed in yet.</p>
        )}
        <Link href="/practice/assignments" className={`mt-2 ${link}`}>
          See the assignments
        </Link>
      </Part>

      <Part id="projects" title="Projects you finished">
        <p className="mt-1 max-w-prose text-evergreen/85">
          You marked these as finished yourself. VIDYORA has not checked them, so they give no level.
        </p>
        {projects.length > 0 ? (
          <Rows>
            {projects.map(({ id, title, practised, finished_at }) => (
              <li key={id} className={row}>
                <div>
                  <h3 className="font-semibold">
                    <Link href={`/practice/projects/${id}`} className={link}>
                      {title}
                    </Link>
                  </h3>
                  <p className="text-evergreen/75">{day(finished_at)}</p>
                </div>
                <p className="lg:py-2">Practised: {practised.join(", ")}</p>
              </li>
            ))}
          </Rows>
        ) : (
          <p className="mt-3">No finished projects yet.</p>
        )}
        <Link href="/practice/projects" className={`mt-2 ${link}`}>
          See the projects
        </Link>
      </Part>

      <Part id="steps" title="Roadmap steps you finished">
        <p className="mt-1 max-w-prose text-evergreen/85">You marked these yourself. VIDYORA has not checked them.</p>
        {careers.length > 0 ? (
          <Rows>
            {careers.map(({ slug, title, steps }) => (
              <li key={slug} className={row}>
                <h3 className="font-semibold">{title}</h3>
                <ul className="list-disc space-y-1 pl-6">
                  {steps.map(({ heading, done_at }) => (
                    <li key={heading}>
                      {heading} <span className="text-evergreen/75">({day(done_at)})</span>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </Rows>
        ) : (
          <p className="mt-3">No finished steps yet.</p>
        )}
        <Link href="/roadmap" className={`mt-2 ${link}`}>
          Open your roadmap
        </Link>
      </Part>

      <Part id="told" title="Skills you told us about">
        <p className="mt-1 max-w-prose text-evergreen/85">These are your own words, with no proof yet.</p>
        {told_us.length > 0 ? (
          <ul className="mt-3 list-disc space-y-1 pl-6">
            {told_us.map(({ label, level }) => (
              <li key={label}>
                {label} <span className="text-evergreen/75">({labelOf(SKILL_LEVELS, level)?.toLowerCase()})</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-3">You have not added any.</p>
        )}
        <Link href="/onboarding/skills" className={`mt-2 ${link}`}>
          {told_us.length > 0 ? "Change your skills" : "Add your skills"}
        </Link>
      </Part>
    </div>
  );
}

const row = "grid gap-x-8 gap-y-2 px-5 py-5 sm:px-6 lg:grid-cols-[17rem_1fr]";

function Part({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={id} className="panel overflow-clip p-5 sm:p-6">
      <h2 id={id} className="text-xl font-semibold">
        {title}
      </h2>
      {children}
    </section>
  );
}

function Rows({ children }: { children: React.ReactNode }) {
  return (
    <ul className="-mx-5 mt-5 divide-y divide-evergreen/10 border-y border-evergreen/10 last:-mb-5 last:border-b-0 sm:-mx-6 sm:last:-mb-6">
      {children}
    </ul>
  );
}

function SkillRow({ skill }: { skill: Skill }) {
  const { name, level, exam, topics, results, first, next } = skill;
  return (
    <li className={row}>
      <div>
        <h3 className="font-semibold">{name}</h3>
        {exam && <p className="text-evergreen/75">In the exam for your goal: {exam}</p>}
      </div>
      <div>
        <p className="flex items-center gap-3 font-semibold">
          <Bars filled={level ? LEVELS[level as Level].bars : 0} />
          {level ? LEVELS[level].name : "No level yet"}
        </p>
        <p className="mt-1">{proof(skill)}</p>
        {results.length > 0 && (
          <details className="mt-1">
            <summary className="min-h-11 cursor-pointer py-2 font-semibold text-ocean">
              See the proof<span className="sr-only">: {name}</span>
            </summary>
            <h4 className="mt-1 font-semibold">Tests</h4>
            <ul>
              {results.map((result) => (
                <TestLink key={result.test} result={result} />
              ))}
            </ul>
            {first && (
              <>
                <h4 className="mt-3 font-semibold">Where you began</h4>
                <ul>
                  <TestLink result={first} />
                </ul>
              </>
            )}
            <h4 className="mt-3 font-semibold">Topics in your last tests</h4>
            <ul className="mt-1 max-w-md">
              {topics.map((topic) => (
                <li key={topic.name} className="flex justify-between gap-x-4">
                  <span>
                    {topic.name}
                    {topic.weak && <strong className="font-semibold"> (study this again)</strong>}
                  </span>
                  <span className="shrink-0">
                    {topic.right} of {topic.asked}
                  </span>
                </li>
              ))}
            </ul>
          </details>
        )}
        <p>
          Next:{" "}
          <Link href={next.link} className={link}>
            {next.title}
            <span className="sr-only"> ({name})</span>
          </Link>
        </p>
      </div>
    </li>
  );
}

function TestLink({ result: { test, name, finished_at, right, asked } }: { result: Result }) {
  return (
    <li>
      <Link href={`/practice/${test}`} className={link}>
        {name}, {day(finished_at)}
      </Link>{" "}
      {right} of {asked} right
    </li>
  );
}

/** One to three steps. The words beside it say the same. */
function Bars({ filled }: { filled: number }) {
  return (
    <span aria-hidden="true" className="flex items-end gap-1">
      {[1, 2, 3].map((step) => (
        <span
          key={step}
          style={{ height: `${step * 0.3 + 0.35}rem` }}
          className={`w-2 rounded-sm ${step <= filled ? "bg-ocean" : "bg-slate/25"}`}
        />
      ))}
    </span>
  );
}
