"use client";

import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { openFresh } from "@/lib/open-fresh";
import { AccountPage } from "./account-page";
import { BadLink } from "./bad-link";
import { useForm } from "./use-form";
import { useLinkToken } from "./use-link-token";

export function VerifyEmailForm() {
  const token = useLinkToken();
  const { busy, failure, submit } = useForm("/auth/verify-email", () => openFresh("/dashboard"), { token });

  if (token === "" || failure?.code === "bad_link" || failure?.fields.includes("token")) {
    return <BadLink next="/login" action="Log in to get a new link" />;
  }
  return (
    <AccountPage step={2} title="Confirm your email" intro="Enter the password you chose, so we know it’s you.">
      <PrivateForm onSubmit={submit} busy={busy} action="Confirm email" busyLabel="Confirming" canSubmit={token !== null}>
        <TextField label="Password" name="password" type="password" autoComplete="current-password" maxLength={128} required />
        <Notice>{failure?.message}</Notice>
      </PrivateForm>
    </AccountPage>
  );
}
