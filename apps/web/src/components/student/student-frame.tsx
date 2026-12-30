import Link from "next/link";
import { Suspense } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { MainMenu } from "@/components/student/main-menu";
import { PageBackdrop } from "@/components/student/page-backdrop";
import { You } from "@/components/student/you";
import { RememberZone } from "@/features/plan/remember-zone";

/** The menu on the left, the student in the corner and one page beside them. */
export function StudentFrame({ children }: { children: React.ReactNode }) {
  return (
    <div className="on-waves relative isolate min-h-dvh bg-mist p-3 lg:flex lg:gap-8 lg:p-4 print:block print:min-h-0 print:bg-white print:p-0">
      <RememberZone />
      <PageBackdrop className="print:hidden" />
      <header className="panel relative p-3 print:hidden lg:sticky lg:top-4 lg:h-[calc(100dvh-2rem)] lg:w-60 lg:shrink-0 lg:overflow-y-auto lg:p-4">
        <Link
          href="/dashboard"
          aria-label="VIDYORA dashboard"
          className="inline-flex min-h-11 items-center px-3 lg:mb-2"
        >
          <BrandLogo />
        </Link>
        <MainMenu look="side" className="mt-2 lg:mt-0" />
      </header>
      <aside aria-label="Signed in" className="absolute top-6 right-6 print:hidden lg:top-7 lg:right-8">
        <Suspense>
          <You />
        </Suspense>
      </aside>
      <div className="min-w-0 flex-1 px-1 pt-7 pb-24 lg:max-w-6xl lg:pt-5 lg:pr-4 lg:[&_h1]:pr-56 print:max-w-none print:p-0">
        {children}
      </div>
    </div>
  );
}
