import type { Metadata } from "next";
import { VerifyEmailForm } from "@/features/accounts/verify-email-form";

export const metadata: Metadata = { title: "Confirm your email | VIDYORA" };

export default function Page() {
  return <VerifyEmailForm />;
}
