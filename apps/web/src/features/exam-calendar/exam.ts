import { day } from "@/features/careers/sources";

export const SUBJECTS = {
  engineering: "Engineering and architecture",
  health: "Medicine and health",
  science: "Science",
  design: "Design and fashion",
  law: "Law",
  business: "Business, accounts and hotels",
  university: "Other university degrees",
  teaching: "Teaching",
  government: "Government jobs",
  defence: "Army, Navy, Air Force and police",
};

export type Subject = keyof typeof SUBJECTS;

/** Must match ExamOutput in apps/api/src/vidyora/modules/exam_calendar/schemas.py */
export type Exam = {
  id: string;
  title: string;
  leads_to: string;
  subjects: Subject[];
  careers: string[];
  opens_on: string | null;
  closes_on: string | null;
  late_until: string | null;
  starts_on: string | null;
  ends_on: string | null;
  days: string | null;
  note: string | null;
  website: string;
  source: string;
  checked_on: string;
  state: "open" | "later" | "closed" | "waiting" | "over";
  admissions: { id: string; title: string }[];
};

export type Calendar = {
  today: string;
  goal: string | null;
  career: string | null;
  planned: { name: string; day: string } | null;
  exams: Exam[];
};

/** "goal" shows the exams for the student's goal, a subject shows its own, and "" shows all. */
export const chosen = (exams: Exam[], show: string, career: string | null) =>
  exams.filter(
    ({ careers, subjects }) =>
      !show || (show === "goal" ? career !== null && careers.includes(career) : subjects.some((one) => one === show)),
  );

/** What the student can do about applying, in one sentence. */
export function applying({ state, opens_on, closes_on, late_until }: Exam, today: string): string | null {
  if (state === "closed") return "Applications are closed.";
  if (state === "later")
    return opens_on && closes_on
      ? `Apply from ${day(opens_on)} to ${day(closes_on)}.`
      : "The dates to apply are not known yet.";
  if (state !== "open" || !closes_on) return null;
  if (closes_on >= today) return `Apply by ${day(closes_on)}.`;
  return late_until && `Apply by ${day(late_until)}, with a late fee.`;
}

export function examDays({ starts_on, ends_on, days }: Exam) {
  if (days) return days;
  if (!starts_on) return "Date not announced";
  return ends_on ? `${day(starts_on)} to ${day(ends_on)}` : day(starts_on);
}
