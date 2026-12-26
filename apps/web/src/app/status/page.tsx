import type { Metadata } from "next";
import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { SystemStatus } from "@/features/system-status/system-status";

export const metadata: Metadata = { title: "System status | VIDYORA" };

export default function StatusPage() {
  return (
    <main className="mx-auto max-w-6xl px-5 py-7 sm:px-10">
      <Link href="/" aria-label="VIDYORA home page">
        <BrandLogo />
      </Link>
      <h1 className="type-display mt-14 text-4xl sm:text-5xl">System status</h1>
      <SystemStatus />
    </main>
  );
}
