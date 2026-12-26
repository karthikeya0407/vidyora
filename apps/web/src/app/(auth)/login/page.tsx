import type { Metadata } from "next";
import { LoginForm } from "@/features/accounts/login-form";

export const metadata: Metadata = { title: "Log in | VIDYORA" };

export default function Page() {
  return <LoginForm />;
}
