"use client";

import Link from "next/link";
import { useState } from "react";
import { Notice } from "@/components/ui/notice";
import { PrivateForm } from "@/components/ui/private-form";
import { TextField } from "@/components/ui/text-field";
import { AccountPage } from "./account-page";
import { TestMailbox } from "./test-mailbox";
import { useForm } from "./use-form";

const FIELD_HELP: Record<string, string> = {
  display_name: "Enter a name without symbols such as < or >.",
  email: "Enter an email address like name@example.com.",
  password: "Use between 12 and 128 characters.",
  birth_date: "Enter a full date of birth.",
};

export function RegisterForm() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const { busy, failure, submit } = useForm("/auth/register", () => setSent(true));

  if (sent) {
    return (
      <AccountPage
        step={1}
        title="Check your email"
        intro={
          <>
            We sent a link to <strong className="break-all">{email}</strong>. Open it to finish creating your account.
          </>
        }
      >
        <TestMailbox />
        <p className="text-evergreen/75">
          {process.env.NODE_ENV === "production"
            ? "Nothing after a few minutes? Look in your spam folder, or reload this page and check the address you typed."
            : "Not there? Reload this page and check the address you typed."}
        </p>
      </AccountPage>
    );
  }

  const help = (field: string) => (failure?.fields.includes(field) ? FIELD_HELP[field] : undefined);
  return (
    <AccountPage step={0} title="Create your account">
      <PrivateForm onSubmit={submit} busy={busy} action="Create account" busyLabel="Creating account">
        <TextField label="Your name" name="display_name" autoComplete="name" maxLength={80} required error={help("display_name")} />
        <TextField
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          maxLength={254}
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          error={help("email")}
        />
        <TextField
          label="Date of birth"
          hint="We only use this to check your age. We don’t save it."
          name="birth_date"
          type="date"
          autoComplete="bday"
          required
          error={help("birth_date")}
        />
        <TextField
          label="Password"
          hint="At least 12 characters. Three or four unrelated words work well."
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={12}
          maxLength={128}
          required
          error={failure?.code === "weak_password" ? failure.message : help("password")}
        />
        <p className="text-evergreen/85">
          Read{" "}
          <Link href="/privacy" className="font-semibold underline underline-offset-4">
            what we keep and who receives it
          </Link>
          .
        </p>
        <Notice>{failure && failure.code !== "weak_password" ? failure.message : null}</Notice>
      </PrivateForm>
      <p>
        Already have an account?{" "}
        <Link href="/login" className="font-semibold underline underline-offset-4">
          Log in
        </Link>
      </p>
    </AccountPage>
  );
}
