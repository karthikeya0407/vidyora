"use client";

import { Notice } from "@/components/ui/notice";
import { goToTitle, useChange } from "@/features/plan/use-change";
import { put } from "@/lib/api";
import { lastDate, type Scholarship } from "./scholarship";

/** On the plan page. The backend sends those that close soonest first. */
export function SavedScholarships({ scholarships, today }: { scholarships: Scholarship[]; today: string }) {
  return (
    <section aria-labelledby="scholarships" className="panel mt-4 overflow-clip">
      <h2 id="scholarships" className="px-5 py-4 text-xl font-semibold sm:px-6">
        Scholarships you saved
      </h2>
      <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
        {scholarships.map((one) => (
          <Row key={one.id} scholarship={one} today={today} />
        ))}
      </ul>
    </section>
  );
}

function Row({ scholarship: one, today }: { scholarship: Scholarship; today: string }) {
  const { busy, problem, change } = useChange();
  return (
    <li className="flex flex-wrap items-center gap-x-6 px-5 py-3 text-lg sm:px-6">
      <div className="min-w-0 flex-1 basis-60">
        <p className="font-semibold">{one.title}</p>
        <p className="text-evergreen/85">{lastDate(one, today)}</p>
        <a
          href={one.apply_url}
          target="_blank"
          rel="noreferrer"
          className="inline-block min-h-11 py-2 font-semibold underline underline-offset-4"
        >
          Official website<span className="sr-only">: {one.title} (opens in a new tab)</span>
        </a>
      </div>
      <div>
        <button
          type="button"
          aria-disabled={busy}
          onClick={() => change(() => put(`/scholarships/${one.id}/saved`, { saved: false }), goToTitle)}
          className="min-h-11 rounded-lg px-3 font-semibold max-sm:-ml-3 text-ocean hover:bg-mist"
        >
          Remove<span className="sr-only">: {one.title}</span>
        </button>
        <Notice>{problem}</Notice>
      </div>
    </li>
  );
}
