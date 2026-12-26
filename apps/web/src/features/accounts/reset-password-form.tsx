"use client";

import Link from "next/link";
import { useState } from "react";
import { buttonStyle } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { AccountPage } from "./account-page";
import { BadLink } from "./bad-link";
import { useForm } from "./use-form";
import { useLinkToken } from "./use-link-token";

export function ResetPasswordForm() {
  const token = useLinkToken();
  const [saved, setSaved] = useState(false);
  const { busy, failure, submit } = useForm("/auth/reset-password", () => setSaved(true), { token });

  if (saved) {
    return (
      <AccountPage title="Password saved" intro="Every device was logged out. Log in with your new password.">
        <Link href="/login" className={buttonStyle()}>
          Log in
        </Link>
      </AccountPage>
    );
  }
  if (token === "" || failure?.code === "bad_link" || failure?.fields.includes("token")) {
    return <BadLink next="/forgot-password" action="Get a new link" />;
  }
  return (
    <AccountPage title="Choose a new password">
      <PrivateForm onSubmit={submit} busy={busy} action="Save password" busyLabel="Saving password" canSubmit={token !== null}>
        <TextField
          label="New password"
          hint="At least 12 characters. Three or four unrelated words work well."
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={12}
          maxLength={128}
          required
        />
        <Notice>{failure?.message}</Notice>
      </PrivateForm>
    </AccountPage>
  );
}
