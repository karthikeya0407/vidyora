import type { Viewport } from "next";

// On phones, the page shrinks when the keyboard opens, so the message box stays in sight.
export const viewport: Viewport = { interactiveWidget: "resizes-content" };

/** The chat fills the screen exactly. Only the messages scroll. */
export default function ChatLayout({ children }: { children: React.ReactNode }) {
  return <main className="flex h-dvh flex-col">{children}</main>;
}
