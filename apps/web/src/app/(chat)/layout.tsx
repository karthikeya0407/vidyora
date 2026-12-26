import type { Viewport } from "next";
import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { MainMenu } from "@/components/student/main-menu";
import { Panel } from "@/features/chat/panel";

// On phones, the page shrinks when the keyboard opens, so the message box stays in sight.
export const viewport: Viewport = { interactiveWidget: "resizes-content" };

/** The chat fills the screen exactly. Only the messages scroll. */
export default function ChatLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-dvh flex-col">
      <header className="flex shrink-0 items-center justify-between gap-6 border-b-2 border-evergreen/10 px-4 py-2 sm:px-6">
        <Link href="/dashboard" aria-label="VIDYORA dashboard">
          <BrandLogo />
        </Link>
        <MainMenu className="flex gap-x-5 text-lg font-semibold max-lg:hidden" />
        <Panel id="main-menu" name="Menu" side className="lg:hidden">
          <MainMenu className="grid text-xl font-semibold" />
        </Panel>
      </header>
      <main className="min-h-0 flex-1">{children}</main>
    </div>
  );
}
