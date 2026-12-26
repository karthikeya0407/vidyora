import Link from "next/link";
import { buttonStyle } from "@/components/ui/button";
import { ChatHeader } from "@/features/chat/chat-header";

export default function ChatNotFound() {
  return (
    <>
      <ChatHeader />
      <div className="p-6">
        <h1 className="type-display text-4xl sm:text-5xl">We don’t have this chat</h1>
        <p className="mt-4 mb-8 text-lg text-evergreen/85">It may have been deleted.</p>
        <Link href="/chat" className={buttonStyle()}>
          Start a new chat
        </Link>
      </div>
    </>
  );
}
