import type { Metadata } from "next";
import { ResetPasswordForm } from "@/features/accounts/reset-password-form";

export const metadata: Metadata = { title: "Choose a new password | VIDYORA" };

export default function Page() {
  return <ResetPasswordForm />;
}
