import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { RoadBackdrop } from "@/features/accounts/road-backdrop";

export default function AccountLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-lg px-5 pb-16">
      <RoadBackdrop />
      <header className="py-7">
        <Link href="/" aria-label="VIDYORA home">
          <BrandLogo />
        </Link>
      </header>
      <main className="pt-6 sm:pt-10">{children}</main>
    </div>
  );
}
