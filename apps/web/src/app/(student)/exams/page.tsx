import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ExamCalendar } from "@/features/exam-calendar/calendar";
import type { Calendar } from "@/features/exam-calendar/exam";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Exam calendar | VIDYORA" };

export default function ExamsPage() {
  return (
    <>
      <h1 className="type-display text-3xl sm:text-4xl">Exam calendar</h1>
      <p className="mt-4 max-w-prose text-lg text-evergreen/85">
        Entrance and government exams in India, with dates from official websites. Dates can change, so check the
        official website before you apply or travel.
      </p>
      <p className="mt-2 text-lg">
        <Link href="/admissions" className="inline-block min-h-11 py-2 font-semibold underline underline-offset-4">
          College admissions: what happens after an exam
        </Link>
      </p>
      <Suspense fallback={<p className="mt-10 text-lg text-evergreen/75">Opening the calendar</p>}>
        <Exams />
      </Suspense>
    </>
  );
}

async function Exams() {
  return <ExamCalendar {...await readPrivate<Calendar>("/exam-calendar")} />;
}
