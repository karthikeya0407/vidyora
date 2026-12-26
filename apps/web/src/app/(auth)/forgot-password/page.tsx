import type { Metadata } from "next";
import { ForgotPasswordForm } from "@/features/accounts/forgot-password-form";

export const metadata: Metadata = { title: "Forgot password | VIDYORA" };

export default function Page() {
  return <ForgotPasswordForm />;
}
