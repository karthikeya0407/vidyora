import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-6xl px-5 pb-20 sm:px-10">
      <header className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 py-7">
        <Link href="/dashboard" aria-label="VIDYORA dashboard">
          <BrandLogo />
        </Link>
        <nav aria-label="Main" className="grid w-full grid-cols-4 gap-x-2 text-base font-semibold sm:flex sm:w-auto sm:flex-wrap sm:gap-x-5 sm:text-lg">
          <Link href="/dashboard" className="py-2 underline-offset-4 hover:underline">
            Dashboard
          </Link>
          <Link href="/roadmap" className="py-2 underline-offset-4 hover:underline">
            Roadmap
          </Link>
          <Link href="/careers" className="py-2 underline-offset-4 hover:underline">
            Careers
          </Link>
          <Link href="/learn" className="py-2 underline-offset-4 hover:underline">
            Learn
          </Link>
          <Link href="/chat" className="py-2 underline-offset-4 hover:underline">
            Ask AI
          </Link>
          <Link href="/profile" className="py-2 underline-offset-4 hover:underline">
            Profile
          </Link>
          <Link href="/account" className="py-2 underline-offset-4 hover:underline">
            Account
          </Link>
        </nav>
      </header>
      <main className="pt-6 sm:pt-10">{children}</main>
    </div>
  );
}
