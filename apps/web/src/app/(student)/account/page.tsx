import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { DeleteAccount } from "@/features/accounts/delete-account";
import { LogoutButtons } from "@/features/accounts/logout-buttons";
import { NameForm } from "@/features/accounts/name-form";
import { getCurrentUser } from "@/lib/current-user";

export const metadata: Metadata = { title: "Your account | VIDYORA" };

export default function AccountPage() {
  return (
    <div className="max-w-2xl">
      <h1 className="type-display text-3xl sm:text-4xl">Your account</h1>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening your account</p>}>
        <Account />
      </Suspense>
    </div>
  );
}

async function Account() {
  const user = await getCurrentUser();
  return (
    <div className="mt-8 space-y-4">
      <section aria-label="Your details" className="panel space-y-6 p-5 sm:p-6">
        <p className="text-lg">
          <span className="block font-semibold">Email</span>
          <span className="break-all">{user.email}</span>
        </p>
        <NameForm savedName={user.display_name} />
      </section>

      <section aria-labelledby="logout-heading" className="panel p-5 sm:p-6">
        <h2 id="logout-heading" className="mb-5 text-2xl font-semibold">
          Log out
        </h2>
        <LogoutButtons />
      </section>

      <section aria-labelledby="download-heading" className="panel p-5 sm:p-6">
        <h2 id="download-heading" className="text-2xl font-semibold">
          Download your data
        </h2>
        <p className="mt-2 mb-5 text-lg text-evergreen/85">
          One file with everything we store about you. Keep it somewhere private.{" "}
          <Link href="/privacy" className="font-semibold underline underline-offset-4">
            How we protect your privacy
          </Link>
        </p>
        <a href="/api/privacy/export" className={buttonStyle("quiet")}>
          Download my data
        </a>
      </section>

      <section aria-labelledby="delete-heading" className="panel p-5 sm:p-6">
        <h2 id="delete-heading" className="text-2xl font-semibold">
          Delete your account
        </h2>
        <p className="mt-2 mb-5 text-lg text-evergreen/85">You can leave at any time, and we delete what we know about you.</p>
        <DeleteAccount />
      </section>
    </div>
  );
}
