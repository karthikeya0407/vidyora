import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { MainMenu } from "@/components/student/main-menu";
import { Panel } from "./panel";

/** For the chat pages that have no chat list beside them. */
export function ChatHeader() {
  return (
    <header className="flex shrink-0 items-center justify-between gap-6 border-b-2 border-evergreen/10 px-4 py-2 sm:px-6">
      <Link href="/dashboard" aria-label="VIDYORA dashboard">
        <BrandLogo />
      </Link>
      <MainMenu className="flex gap-x-5 text-lg font-semibold max-lg:hidden" />
      <Panel id="main-menu" name="Menu" side className="lg:hidden">
        <MainMenu className="grid text-xl font-semibold" />
      </Panel>
    </header>
  );
}
