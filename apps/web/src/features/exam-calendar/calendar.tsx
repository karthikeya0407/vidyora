"use client";

import Link from "next/link";
import { Fragment, useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { SelectField } from "@/components/ui/select-field";
import { day } from "@/features/careers/sources";
import { daysLeft } from "@/features/plan/plan";
import { useChange } from "@/features/plan/use-change";
import { daysBetween } from "@/features/scholarships/scholarship";
import { put } from "@/lib/api";
import { useReady } from "@/lib/use-ready";
import { applying, chosen, examDays, SUBJECTS, type Calendar, type Exam } from "./exam";

const PARTS = [
  { state: "open", title: "Apply now", about: null },
  { state: "later", title: "Apply later", about: null },
  {
    state: "closed",
    title: "Exam coming up",
    about: "Applications are closed. These dates are for students who applied.",
  },
  {
    state: "waiting",
    title: "Date not announced",
    about: "The official websites did not show the next date when we looked.",
  },
  { state: "over", title: "Finished", about: "Look for the next one on the official website." },
] as const;

const link = "inline-block min-h-11 py-2 font-semibold underline underline-offset-4";

export function ExamCalendar({ today, goal, career, planned, exams }: Calendar) {
  const ready = useReady();
  const forGoal = chosen(exams, "goal", career).length > 0;
  const [show, setShow] = useState(forGoal ? "goal" : "");
  const found = chosen(exams, show, career);
  const open = found.filter(({ state }) => state === "open").length;

  return (
    <>
      <fieldset disabled={!ready} className="panel mt-6 p-5 sm:p-6">
        <legend className="sr-only">Choose exams</legend>
        <div className="max-w-md">
          <SelectField
            label="Which exams?"
            value={show}
            onChange={setShow}
            emptyLabel="All exams"
            options={[
              ...(forGoal ? [{ value: "goal", label: `For my goal: ${goal}` }] : []),
              ...Object.entries(SUBJECTS).map(([value, label]) => ({ value, label })),
            ]}
          />
        </div>
        {goal && !forGoal && (
          <p className="mt-4 text-lg text-evergreen/85">We have no exam for your goal, {goal}, in this calendar yet.</p>
        )}
      </fieldset>

      <p role="status" className="mt-8 text-lg">
        {found.length} {found.length === 1 ? "exam" : "exams"}, {open || "none"} open for applications now
      </p>
      <div className="mt-4 space-y-4">
        {PARTS.map((part) => {
          const items = found.filter(({ state }) => state === part.state);
          return (
            items.length > 0 && (
              <section key={part.state} aria-labelledby={part.state} className="panel overflow-clip">
                <div className="px-5 py-4 sm:px-6">
                  <h2 id={part.state} className="text-xl font-semibold">
                    {part.title}
                  </h2>
                  {part.about && <p className="mt-1 text-lg text-evergreen/85">{part.about}</p>}
                </div>
                <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
                  {items.map((exam) => (
                    <Row key={exam.id} exam={exam} today={today} planned={planned} ready={ready} />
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

type RowProps = { exam: Exam; today: string; planned: Calendar["planned"]; ready: boolean };

function Row({ exam, today, planned, ready }: RowProps) {
  const apply = exam.state === "closed" ? null : applying(exam, today);
  const coming = exam.starts_on !== null && exam.starts_on > today;
  return (
    <li className="grid gap-x-8 gap-y-2 px-5 py-5 text-lg sm:px-6 lg:grid-cols-[17rem_1fr]">
      <div>
        <h3 className="font-semibold">{exam.title}</h3>
        <p className="text-evergreen/75">{exam.leads_to}</p>
      </div>
      <div>
        {apply && <p className="font-semibold">{apply}</p>}
        {exam.starts_on && (
          <p className={apply ? "mt-1" : "font-semibold"}>
            Exam: {examDays(exam)}
            {coming && exam.starts_on && ` (${daysLeft(daysBetween(today, exam.starts_on))})`}
          </p>
        )}
        {exam.note && <p className="mt-1">{exam.note}</p>}
        {exam.admissions.length > 0 && (
          <p className="mt-1">
            After the exam:{" "}
            {exam.admissions.map(({ id, title }, index) => (
              <Fragment key={id}>
                {index > 0 && ", "}
                <Link href={`/admissions/${id}`} className={link}>
                  {title}
                </Link>
              </Fragment>
            ))}
          </p>
        )}
        <p className="mt-1 text-base text-evergreen/75">Checked on {day(exam.checked_on)}.</p>
        <p className="mt-1 flex flex-wrap gap-x-6">
          <Official href={exam.website} title={exam.title}>
            Official website
          </Official>
          {exam.source !== exam.website && (
            <Official href={exam.source} title={exam.title}>
              Where we read the dates
            </Official>
          )}
        </p>
        {coming && exam.starts_on && (
          <AddToPlan
            name={exam.title}
            day={exam.starts_on}
            severalDays={exam.days !== null || exam.ends_on !== null}
            planned={planned}
            ready={ready}
          />
        )}
      </div>
    </li>
  );
}

type AddProps = { name: string; day: string; severalDays: boolean; planned: Calendar["planned"]; ready: boolean };

/** The plan keeps one exam, so we ask before replacing another one. */
function AddToPlan({ name, day: examDay, severalDays, planned, ready }: AddProps) {
  const [asking, setAsking] = useState(false);
  const { busy, problem, change } = useChange();
  const save = () =>
    change(
      () => put("/plan/exam", { name, day: examDay }),
      () => setAsking(false),
    );

  if (planned?.name === name && planned.day === examDay)
    return (
      <p role="status" className="mt-2">
        In your plan.{severalDays && " It uses the first exam day. Change it there when you know yours."}{" "}
        <Link href="/plan" className={link}>
          Open your plan
        </Link>
      </p>
    );
  return (
    <div className="mt-2 space-y-3">
      {asking && planned ? (
        <div role="group" aria-label="Replace the exam in your plan" className="space-y-3">
          <p>
            Your plan can hold one exam. This will replace {planned.name}, {day(planned.day)}.
          </p>
          <div className="flex flex-wrap gap-3">
            <Button autoFocus disabled={busy} onClick={save}>
              {busy ? "Saving" : "Replace it"}
            </Button>
            <Button look="quiet" disabled={busy} onClick={() => setAsking(false)}>
              Keep my exam
            </Button>
          </div>
        </div>
      ) : (
        <Button look="quiet" disabled={!ready || busy} onClick={() => (planned ? setAsking(true) : save())}>
          {busy ? "Saving" : "Add to my plan"}
          <span className="sr-only">: {name}</span>
        </Button>
      )}
      <Notice>{problem}</Notice>
    </div>
  );
}

function Official({ href, title, children }: { href: string; title: string; children: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className={link}>
      {children}
      <span className="sr-only">: {title} (opens in a new tab)</span>
    </a>
  );
}
