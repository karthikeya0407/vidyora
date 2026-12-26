import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { MainMenu } from "@/components/student/main-menu";
import { ChatIcon } from "@/features/chat/chat-icon";

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-6xl px-5 pb-28 sm:px-10">
      <header className="flex flex-wrap items-center justify-between gap-x-8 gap-y-2 py-7">
        <Link href="/dashboard" aria-label="VIDYORA dashboard">
          <BrandLogo />
        </Link>
        <MainMenu className="grid w-full grid-cols-4 gap-x-2 text-base font-semibold sm:flex sm:w-auto sm:flex-wrap sm:gap-x-5 sm:text-lg" />
      </header>
      <main className="pt-6 sm:pt-10">{children}</main>
      <ChatIcon />
    </div>
  );
}
