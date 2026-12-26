"use client";

import { useState } from "react";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { AccountPage } from "./account-page";
import { TestMailbox } from "./test-mailbox";
import { useForm } from "./use-form";

export function ForgotPasswordForm() {
  const [sent, setSent] = useState(false);
  const { busy, failure, submit } = useForm("/auth/forgot-password", () => setSent(true));

  if (sent) {
    return (
      <AccountPage
        title="Check your email"
        intro="If that address has an account, we sent it a link for choosing a new password. The link works for 1 hour."
      >
        <TestMailbox />
      </AccountPage>
    );
  }
  return (
    <AccountPage title="Choose a new password" intro="We’ll email you a link.">
      <PrivateForm onSubmit={submit} busy={busy} action="Send link" busyLabel="Sending link">
        <TextField label="Email" name="email" type="email" autoComplete="username" required />
        <Notice>{failure?.message}</Notice>
      </PrivateForm>
    </AccountPage>
  );
}
