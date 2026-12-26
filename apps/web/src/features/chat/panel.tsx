"use client";

import type { MouseEvent, ReactNode } from "react";

type Props = { id: string; name: string; side?: boolean; className?: string; children: ReactNode };

/** A button that opens a panel over the page. Escape or a tap outside closes it. */
export function Panel({ id, name, side = false, className = "", children }: Props) {
  // A link in the panel can lead to the page it is already on, so close it here.
  const closeAfterLink = (event: MouseEvent<HTMLDivElement>) => {
    if ((event.target as Element).closest("a")) event.currentTarget.hidePopover();
  };
  return (
    <>
      <button
        type="button"
        popoverTarget={id}
        className={`min-h-11 shrink-0 rounded-full border-2 border-slate/40 px-4 text-lg font-semibold hover:border-ocean hover:bg-mist ${className}`}
      >
        {name}
      </button>
      <div
        id={id}
        popover="auto"
        role="dialog"
        aria-label={name}
        onClick={closeAfterLink}
        className={`overflow-y-auto bg-white p-6 text-evergreen backdrop:bg-evergreen/45 ${
          side
            ? "h-dvh max-h-none w-76 max-w-[85vw] open:flex open:flex-col"
            : "m-auto max-h-[85dvh] w-[min(40rem,calc(100vw-2rem))] rounded-2xl"
        }`}
      >
        <button
          type="button"
          popoverTarget={id}
          popoverTargetAction="hide"
          className="mb-3 min-h-11 shrink-0 self-start text-lg font-semibold underline underline-offset-4"
        >
          Close
        </button>
        {children}
      </div>
    </>
  );
}
