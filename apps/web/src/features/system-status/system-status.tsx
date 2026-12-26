"use client";

import { useEffect, useState } from "react";
import { CHECKING, checkSystem, type StopState } from "./check-system";

const REFRESH_MS = 5000;
// Longer than the backend needs to notice a stopped database, so the right part gets blamed.
const TIMEOUT_MS = 12000;

const LABELS: Record<StopState, string> = {
  checking: "Checking",
  working: "Working",
  down: "Not working",
  unknown: "Cannot be checked",
};

function Marker({ state }: { state: StopState }) {
  const working = state === "working";
  return (
    <span
      aria-hidden="true"
      className={`grid size-9 shrink-0 place-items-center rounded-full border-2 text-lg font-bold ${
        working ? "border-bright bg-bright text-evergreen" : "border-dashed border-evergreen/75"
      }`}
    >
      {working ? "✓" : state === "down" ? "!" : ""}
    </span>
  );
}

export function SystemStatus() {
  const [system, setSystem] = useState(CHECKING);

  useEffect(() => {
    const page = new AbortController();
    let timer: ReturnType<typeof setTimeout>;

    async function refresh() {
      const next = await checkSystem(AbortSignal.any([page.signal, AbortSignal.timeout(TIMEOUT_MS)]));
      if (page.signal.aborted) return;
      setSystem(next);
      timer = setTimeout(refresh, REFRESH_MS);
    }

    void refresh();
    return () => {
      page.abort();
      clearTimeout(timer);
    };
  }, []);

  const stops: { name: string; state: StopState }[] = [
    { name: "Website", state: "working" },
    { name: "Backend", state: system.backend },
    { name: "Database", state: system.database },
  ];

  return (
    <section aria-labelledby="status-heading" className="mt-20 rounded-2xl bg-mist p-6 sm:mt-28 sm:p-10">
      <h2 id="status-heading" className="text-2xl font-semibold">
        Is everything connected?
      </h2>
      <div role="status">
        <ol className="mt-7 flex flex-col sm:flex-row">
          {stops.map(({ name, state }, index) => (
            <li key={name} className={`flex flex-col sm:flex-row sm:items-center ${index > 0 ? "sm:flex-1" : ""}`}>
              {index > 0 && (
                <span
                  aria-hidden="true"
                  className={`ml-4 h-6 border-l-2 sm:mx-5 sm:h-0 sm:flex-1 sm:border-t-2 sm:border-l-0 ${
                    state === "working" ? "border-bright" : "border-dashed border-evergreen/50"
                  }`}
                />
              )}
              <span className="flex items-center gap-3">
                <Marker state={state} />
                <span className="leading-tight">
                  <span className="block text-lg font-semibold">{name}</span>
                  <span className="text-evergreen/75">{LABELS[state]}</span>
                </span>
              </span>
            </li>
          ))}
        </ol>
        {system.help && <p className="mt-7 max-w-prose text-lg">{system.help}</p>}
      </div>
    </section>
  );
}
