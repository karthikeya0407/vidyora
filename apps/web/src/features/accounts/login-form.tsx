"use client";

import Link from "next/link";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { openFresh } from "@/lib/open-fresh";
import { forget } from "@/lib/unsaved";
import { AccountPage } from "./account-page";
import { TestMailbox } from "./test-mailbox";
import { useForm } from "./use-form";

export function LoginForm() {
  const { busy, failure, submit } = useForm("/auth/login", () => {
    forget();
    openFresh("/dashboard");
  });

  return (
    <AccountPage title="Log in">
      <PrivateForm onSubmit={submit} busy={busy} action="Log in" busyLabel="Logging in">
        <TextField label="Email" name="email" type="email" autoComplete="username" required />
        <TextField label="Password" name="password" type="password" autoComplete="current-password" maxLength={128} required />
        <Notice>{failure?.message}</Notice>
        {failure?.code === "email_not_confirmed" && <TestMailbox />}
      </PrivateForm>
      <p>
        <Link href="/forgot-password" className="font-semibold underline underline-offset-4">
          I forgot my password
        </Link>
      </p>
      <p>
        New to VIDYORA?{" "}
        <Link href="/register" className="font-semibold underline underline-offset-4">
          Create an account
        </Link>
      </p>
    </AccountPage>
  );
}
