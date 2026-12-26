import Link from "next/link";
import { day } from "@/features/careers/sources";
import type { PastWriting } from "./assignment";

export function PastWritings({ past, name }: { past: PastWriting[]; name: string }) {
  if (past.length === 0) return null;
  return (
    <section aria-labelledby="past" className="panel mt-6 overflow-clip">
      <h2 id="past" className="px-5 py-4 text-xl font-semibold sm:px-6">
        {name}
      </h2>
      <ul className="divide-y divide-evergreen/10 border-t border-evergreen/10">
        {past.map(({ id, title, handed_in_at, words, has_feedback }) => (
          <li key={id} className="flex flex-wrap items-center gap-x-6 gap-y-1 px-5 py-3 text-lg sm:px-6">
            <Link href={`/practice/assignments/writings/${id}`} className="font-semibold underline underline-offset-4">
              {title}
              <span className="sr-only">
                , {words} words on {day(handed_in_at)}
              </span>
            </Link>
            <span className="text-evergreen/75">
              {day(handed_in_at)}, {words} words
            </span>
            {has_feedback && <span className="ml-auto font-semibold">Has feedback</span>}
          </li>
        ))}
      </ul>
    </section>
  );
}
