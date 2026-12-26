/** Must match apps/api/src/vidyora/modules/practice/schemas.py */
export type Topic = { name: string; right: number; asked: number; weak: boolean };
export type Subject = { id: string; name: string; about: string; topics: Topic[] };
export type PracticeHome = {
  questions: number;
  minutes: number;
  subjects: Subject[];
  open: { id: string; subject: string } | null;
  past: { id: string; subject: string; finished_at: string; right: number; total: number }[];
};

export type Question = {
  id: string;
  topic: string;
  question: string;
  options: string[];
  chosen: number | null;
  answer: number | null;
  why: string | null;
};
export type PracticeTest = {
  id: string;
  subject: string;
  finished: boolean;
  seconds_left: number | null;
  right: number | null;
  questions: Question[];
};

/** 125 seconds become "2:05". */
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

/** Topics with at least one mistake, in the order they first appear. */
export function toStudyAgain(questions: Question[]): string[] {
  return [...new Set(questions.filter(({ chosen, answer }) => chosen !== answer).map(({ topic }) => topic))];
}
