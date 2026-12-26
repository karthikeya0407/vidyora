"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { openFresh } from "@/lib/open-fresh";
import { useForm } from "./use-form";

export function DeleteAccount() {
  const [open, setOpen] = useState(false);
  const { busy, failure, submit } = useForm("/privacy/delete-account", () => openFresh("/account-deleted"));

  if (!open) {
    return (
      <Button look="quiet" onClick={() => setOpen(true)}>
        Delete my account
      </Button>
    );
  }
  return (
    <div className="rounded-2xl border-2 border-dashed border-evergreen/75 p-6">
      <p className="mb-6 text-lg">
        <strong>This cannot be undone.</strong> Your account, goals and every answer in your profile will be deleted
        straight away. If you want a copy, download your data first.
      </p>
      <PrivateForm
        onSubmit={submit}
        busy={busy}
        action="Delete everything"
        busyLabel="Deleting"
        secondary={
          <Button look="quiet" disabled={busy} onClick={() => setOpen(false)}>
            Keep my account
          </Button>
        }
      >
        <TextField
          label="Password"
          hint="Enter it to show that it’s really you."
          name="password"
          type="password"
          autoComplete="current-password"
          maxLength={128}
          required
          autoFocus
        />
        <Notice>{failure?.message}</Notice>
      </PrivateForm>
    </div>
  );
}
