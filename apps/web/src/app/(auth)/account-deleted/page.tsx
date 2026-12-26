import type { Metadata } from "next";
import { AccountPage } from "@/features/accounts/account-page";

export const metadata: Metadata = { title: "Account deleted | VIDYORA" };

export default function AccountDeletedPage() {
  return (
    <AccountPage
      title="Your account is deleted"
      intro="Everything in your profile is gone. We wish you well, and you can create a new account at any time."
    />
  );
}
