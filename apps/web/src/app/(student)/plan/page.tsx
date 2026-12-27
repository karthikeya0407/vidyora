import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { AddTask, Coming } from "@/features/plan/own-tasks";
import { daysLeft, duration, fullDay, minutesOf, weekday, type Plan } from "@/features/plan/plan";
import { PlanButtons } from "@/features/plan/plan-button";
import { ExamDate, WhatComesFirst } from "@/features/plan/plan-settings";
import { TaskRow } from "@/features/plan/task-row";
import { SavedScholarships } from "@/features/scholarships/saved";
import type { Scholarship } from "@/features/scholarships/scholarship";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Your plan | VIDYORA" };

export default function PlanPage() {
  return (
    <Suspense fallback={<p className="text-lg text-evergreen/75">Opening your plan</p>}>
      <YourPlan />
    </Suspense>
  );
}

const link = "font-semibold underline underline-offset-4";

async function YourPlan() {
  const [plan, { scholarships }] = await Promise.all([
    readPrivate<Plan>("/plan"),
    readPrivate<{ scholarships: Scholarship[] }>("/scholarships"),
  ]);
  const saved = scholarships.filter((one) => one.saved);
  return (
    <>
      <h1 id="plan-title" tabIndex={-1} className="type-display text-3xl outline-none sm:text-4xl">
        What to do today
      </h1>
      <p className="mt-2 text-lg text-evergreen/85">
        {fullDay(plan.today)}
        {plan.exam && (
          <strong className="block font-semibold text-evergreen">
            {plan.exam.name} is {daysLeft(plan.exam.days_left)}
          </strong>
        )}
      </p>
      {plan.state !== "study" && <Resting plan={plan} />}
      {(plan.state === "study" || plan.tasks.length > 0) && <Tasks plan={plan} />}
      {plan.state !== "break" && (
        <div className="panel mt-4 p-5 sm:p-6">
          <AddTask today={plan.today} />
        </div>
      )}
      {plan.coming.length > 0 && <Coming tasks={plan.coming} />}
      {saved.length > 0 && <SavedScholarships scholarships={saved} today={plan.today} />}
      <Week plan={plan} />
      <section aria-labelledby="change" className="panel mt-4 p-5 text-lg sm:p-6">
        <h2 id="change" className="text-xl font-semibold">
          Change your plan
        </h2>
        <p className="mt-2 max-w-prose text-evergreen/85">
          {plan.time_guessed
            ? "You have not told us your study time, so we use 30 minutes from Monday to Saturday where it is missing."
            : `Your plan fits into ${duration(plan.minutes)} on each study day.`}{" "}
          <Link href="/onboarding/time" className={link}>
            {plan.time_guessed ? "Choose your study time" : "Change your study time"}
          </Link>
        </p>
        <WhatComesFirst saved={plan.first} />
        <ExamDate exam={plan.exam} today={plan.today} />
        {plan.state !== "break" && (
          <>
            <h3 className="mt-6 font-semibold">Take a break</h3>
            <p className="mt-1 max-w-prose text-evergreen/85">
              Your progress is kept. Your own tasks wait until you return, and the rest is planned again.
            </p>
            <PlanButtons
              choices={[
                { label: "1 day", days: 1, look: "quiet" },
                { label: "3 days", days: 3, look: "quiet" },
                { label: "1 week", days: 7, look: "quiet" },
              ]}
            />
          </>
        )}
      </section>
    </>
  );
}

function Tasks({ plan: { tasks, lighter, next_day, has_roadmap, exam } }: { plan: Plan }) {
  const left = tasks.filter(({ done }) => !done);
  const nextDay = weekday(next_day);
  return (
    <>
      <section aria-labelledby="tasks" className="panel mt-6 overflow-clip">
        <h2 id="tasks" className="px-5 py-4 text-xl font-semibold sm:px-6">
          {left.length > 0
            ? `${duration(minutesOf(left))} to go`
            : tasks.length > 0
              ? "You finished today’s plan"
              : "Nothing is planned for today"}
        </h2>
        {lighter && left.length > 0 && (
          <p className="px-5 pb-4 text-lg text-evergreen/85 sm:px-6">
            {exam?.days_left === 1
              ? "Your exam is tomorrow, so today is shorter. Rest well tonight."
              : "Your last days were too full, so today is shorter."}
          </p>
        )}
        {tasks.length > 0 && (
          <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
            {tasks.map((task) => (
              <TaskRow key={task.id} task={task} nextDay={nextDay} />
            ))}
          </ul>
        )}
        {left.length === 0 && (
          <p className="border-t border-evergreen/10 px-5 py-4 text-lg text-evergreen/85 sm:px-6">
            Your next plan is ready on {nextDay}.
          </p>
        )}
      </section>
      {!has_roadmap && (
        <section aria-labelledby="goal" className="panel mt-4 p-5 text-lg sm:p-6">
          <h2 id="goal" className="text-xl font-semibold">
            Your plan needs a goal
          </h2>
          <p className="mt-1 mb-5 max-w-prose text-evergreen/85">
            Choose one of the careers we have checked steps for. Your plan will then follow its roadmap.
          </p>
          <Link href="/careers" className={buttonStyle()}>
            Explore careers
          </Link>
        </section>
      )}
    </>
  );
}

function Resting({ plan: { back_on, next_day, state, exam } }: { plan: Plan }) {
  return (
    <section aria-labelledby="rest" className="panel mt-6 p-5 text-lg sm:p-6">
      <h2 id="rest" className="text-xl font-semibold">
        {state === "exam" ? `Good luck in ${exam?.name}` : back_on ? "You are on a break" : "Today is a rest day"}
      </h2>
      <p className="mt-1 text-evergreen/85">
        {state === "exam" && "We planned nothing new for today. "}Your next plan is ready on {fullDay(next_day)}.
      </p>
      {state !== "exam" && (
        <PlanButtons
          choices={[
            back_on ? { label: "End the break now", days: null } : { label: "Study today anyway", look: "quiet" },
          ]}
        />
      )}
    </section>
  );
}

function Week({ plan: { week, last_week, today } }: { plan: Plan }) {
  const done = week.reduce((sum, day) => sum + day.done, 0);
  const most = Math.max(30, ...week.map(({ planned }) => planned));
  return (
    <section aria-labelledby="week" className="panel mt-4 p-5 text-lg sm:p-6">
      <h2 id="week" className="text-xl font-semibold">
        Your week
      </h2>
      <p className="mt-1 text-evergreen/85">
        You finished tasks worth {duration(done)} this week. Last week it was {duration(last_week)}.
      </p>
      <ol className="mt-5 grid max-w-2xl grid-cols-7 gap-1 text-center sm:gap-3">
        {week.map((day) => (
          <li
            key={day.day}
            aria-current={day.day === today ? "date" : undefined}
            className="rounded-lg py-2 aria-[current]:bg-mist aria-[current]:font-semibold"
          >
            <span aria-hidden="true">
              <span className="relative mx-auto flex h-20 w-6 items-end overflow-clip rounded-md">
                <span
                  className="absolute inset-x-0 bottom-0 rounded-md border-2 border-slate/40"
                  style={height(day.planned, most)}
                />
                <span className="absolute inset-x-0 bottom-0 rounded-md bg-ocean" style={height(day.done, most)} />
              </span>
              <span className="mt-2 block text-base">{weekday(day.day, "short")}</span>
              <span className="block text-sm">
                {day.planned ? `${day.done}/${day.planned}` : day.study ? "–" : "Rest"}
              </span>
            </span>
            <span className="sr-only">
              {weekday(day.day)}:{" "}
              {day.planned
                ? `${day.done} of ${duration(day.planned)} finished`
                : day.study
                  ? "study day, no plan"
                  : "rest day"}
            </span>
          </li>
        ))}
      </ol>
      <p className="mt-4 text-evergreen/75">
        Minutes finished and planned. Each day’s plan is made on that day, from your roadmap and your latest results.
      </p>
    </section>
  );
}

const height = (minutes: number, most: number) => ({
  height: `${(100 * minutes) / most}%`,
  display: minutes ? undefined : "none",
});
