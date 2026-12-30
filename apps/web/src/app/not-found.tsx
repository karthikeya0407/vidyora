import type { Metadata } from "next";
import Link from "next/link";
import { buttonStyle } from "@/components/ui/button";
import { AccountPage } from "@/features/accounts/account-page";
import AccountLayout from "./(auth)/layout";

export const metadata: Metadata = { title: "Page not found | VIDYORA" };

/** For an address that no part of the website knows. */
export default function NotFound() {
  return (
    <AccountLayout>
      <AccountPage title="We don’t have this page" intro="The link may be old, or the address may have a typing mistake.">
        <Link href="/" className={buttonStyle()}>
          Go to the home page
        </Link>
      </AccountPage>
    </AccountLayout>
  );
}
