import Link from "next/link";
import { buttonStyle } from "@/components/ui/button";

export default function NotFound() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">We don’t have this page</h1>
      <p className="mt-4 mb-8 text-lg text-evergreen/85">The link may be old, or the career may not be added yet.</p>
      <Link href="/careers" className={buttonStyle()}>
        See every career
      </Link>
    </>
  );
}
