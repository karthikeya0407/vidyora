"use client";

import { useState } from "react";
import { SaveButton } from "@/components/ui/save-button";
import { SelectField } from "@/components/ui/select-field";
import { day } from "@/features/careers/sources";
import { educationLevels, INDIAN_STATES } from "@/features/onboarding/choices";
import { useReady } from "@/lib/use-ready";
import { fits, GROUPS, lastDate, type Group, type Scholarship } from "./scholarship";

const LEVELS = educationLevels("IN").filter(({ value }) => value !== "other");
const STATES = INDIAN_STATES.map((name) => ({ value: name, label: name }));
const PARTS = [
  { state: "open", title: "Open now", about: null },
  { state: "unknown", title: "Check the last date", about: "The official pages we read do not show one last date." },
  {
    state: "closed",
    title: "Closed for now",
    about: "Many scholarships take applications once a year. Look for new dates on the official page.",
  },
] as const;

const link = "font-semibold underline underline-offset-4";

type Props = { scholarships: Scholarship[]; today: string; level: string; state: string };

/** Everything ticked here stays in this browser. Never send it, save it or put it in the address. */
export function ScholarshipFinder({ scholarships, today, ...known }: Props) {
  const ready = useReady();
  const [level, setLevel] = useState(known.level);
  const [state, setState] = useState(known.state);
  const [groups, setGroups] = useState<Group[]>([]);
  const found = scholarships.filter((one) => fits(one, { level, state, groups }));
  const open = found.filter((one) => one.state === "open").length;

  return (
    <>
      <fieldset disabled={!ready} className="panel mt-6 p-5 sm:p-6">
        <legend className="sr-only">About you</legend>
        <div className="grid gap-x-5 gap-y-4 sm:grid-cols-2">
          <SelectField
            label="What are you studying?"
            value={level}
            onChange={setLevel}
            emptyLabel="Any level"
            options={LEVELS}
          />
          <SelectField label="Your state" value={state} onChange={setState} emptyLabel="Any state" options={STATES} />
        </div>
        <details className="mt-5 text-lg">
          <summary className="min-h-11 cursor-pointer py-2 font-semibold">
            Which of these are true for you?{groups.length > 0 && ` (${groups.length} ticked)`}
          </summary>
          <p id="private" className="mt-1 max-w-prose text-evergreen/85">
            Some scholarships are only for certain students. Tick everything that is true. Your ticks stay in this
            browser. VIDYORA does not receive or save them.
          </p>
          <div
            role="group"
            aria-label="True for you"
            aria-describedby="private"
            className="mt-3 grid gap-x-8 sm:grid-cols-2"
          >
            {(Object.keys(GROUPS) as Group[]).map((group) => (
              <label key={group} className="flex min-h-12 items-center gap-3">
                <input
                  type="checkbox"
                  checked={groups.includes(group)}
                  onChange={({ target: { checked } }) =>
                    setGroups(checked ? [...groups, group] : groups.filter((one) => one !== group))
                  }
                  className="size-6 shrink-0 accent-ocean"
                />
                {GROUPS[group]}
              </label>
            ))}
          </div>
        </details>
      </fieldset>

      <p role="status" className="mt-8 text-lg">
        {found.length} {found.length === 1 ? "scholarship" : "scholarships"} may fit you, {open || "none"} open now
      </p>
      <p className="mt-1 max-w-prose text-lg text-evergreen/85">
        Save a scholarship to see its last date in your plan. VIDYORA then keeps its name in your account. If it is only
        for one group of students, that name can show that you belong to the group.
      </p>
      <div className="mt-4 space-y-4">
        {PARTS.map((part) => {
          const items = found.filter((one) => one.state === part.state);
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
                  {items.map((one) => (
                    <Row key={one.id} scholarship={one} today={today} />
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

function Row({ scholarship: one, today }: { scholarship: Scholarship; today: string }) {
  return (
    <li className="grid gap-x-8 gap-y-2 px-5 py-5 text-lg sm:px-6 lg:grid-cols-[17rem_1fr]">
      <div>
        <h3 className="font-semibold">{one.title}</h3>
        <p className="text-evergreen/75">{one.provider}</p>
      </div>
      <div>
        <p className="font-semibold">{lastDate(one, today)}</p>
        <p className="mt-1">{one.pays}</p>
        {one.income && <p className="mt-1">Family income: {one.income}</p>}
        <details className="mt-1">
          <summary className="min-h-11 cursor-pointer py-2 font-semibold text-ocean">
            Who can apply<span className="sr-only">: {one.title}</span>
          </summary>
          <ul className="list-disc space-y-1 pl-6">
            {one.rules.map((rule) => (
              <li key={rule}>{rule}</li>
            ))}
          </ul>
          {one.note && <p className="mt-3">{one.note}</p>}
          <p className="mt-3 text-base text-evergreen/75">
            Rules: {one.rules_dated ?? "no date on them"}. We read the official pages on {day(one.checked_on)}.
          </p>
        </details>
        <p className="mt-1 flex flex-wrap gap-x-6">
          <Official href={one.apply_url} title={one.title}>
            Official website
          </Official>
          {one.rules_url !== one.apply_url && (
            <Official href={one.rules_url} title={one.title}>
              Official rules
            </Official>
          )}
        </p>
        <div className="mt-2">
          <SaveButton path={`/scholarships/${one.id}/saved`} title={one.title} saved={one.saved} />
        </div>
      </div>
    </li>
  );
}

function Official({ href, title, children }: { href: string; title: string; children: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className={`inline-block min-h-11 py-2 ${link}`}>
      {children}
      <span className="sr-only">: {title} (opens in a new tab)</span>
    </a>
  );
}
