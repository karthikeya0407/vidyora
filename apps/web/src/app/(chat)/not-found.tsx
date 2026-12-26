import Link from "next/link";
import { StudentFrame } from "@/components/student/student-frame";
import { buttonStyle } from "@/components/ui/button";

export default function ChatNotFound() {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <StudentFrame>
        <h1 className="type-display text-3xl sm:text-4xl">We don’t have this chat</h1>
        <p className="mt-4 mb-8 text-lg text-evergreen/85">It may have been deleted.</p>
        <Link href="/chat" className={buttonStyle()}>
          Start a new chat
        </Link>
      </StudentFrame>
    </div>
  );
}
