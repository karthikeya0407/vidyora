import type { ReactNode } from "react";

/** A problem message. Screen readers announce it as soon as it appears. */
export function Notice({ children }: { children: ReactNode }) {
  return (
    <div role="alert">
      {children && (
        <p className="flex gap-3 rounded-lg bg-slate p-4 text-white text-lg leading-snug">
          <strong aria-hidden="true">!</strong>
          <span>{children}</span>
        </p>
      )}
    </div>
  );
}
