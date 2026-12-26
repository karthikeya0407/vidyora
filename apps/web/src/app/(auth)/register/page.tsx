import type { Metadata } from "next";
import { RegisterForm } from "@/features/accounts/register-form";

export const metadata: Metadata = { title: "Create your account | VIDYORA" };

export default function Page() {
  return <RegisterForm />;
}
