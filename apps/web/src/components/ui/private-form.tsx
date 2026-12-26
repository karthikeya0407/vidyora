"use client";

import { useSyncExternalStore, type FormEventHandler, type ReactNode } from "react";
import { Button } from "./button";

const noChanges = () => () => {};

/**
 * Every form that contains private details must use this.
 *
 * Until the page's scripts load, a browser would send the form by itself, and by default it
 * puts the contents, passwords included, in the web address. So the button waits until we are
 * ready, and method="post" keeps the contents out of the address whatever happens.
 */
export function PrivateForm({
  onSubmit,
  busy,
  action,
  busyLabel,
  canSubmit = true,
  secondary,
  children,
}: {
  onSubmit: FormEventHandler<HTMLFormElement>;
  busy: boolean;
  action: string;
  busyLabel: string;
  canSubmit?: boolean;
  /** Shown beside the main button. */
  secondary?: ReactNode;
  children: ReactNode;
}) {
  const ready = useSyncExternalStore(noChanges, () => true, () => false);
  return (
    <form method="post" onSubmit={onSubmit} className="space-y-6">
      {children}
      <div className="flex flex-wrap gap-4">
        <Button type="submit" disabled={!ready || busy || !canSubmit} className="flex-1 whitespace-nowrap">
          {busy ? busyLabel : action}
        </Button>
        {secondary}
      </div>
    </form>
  );
}
