/** Must match apps/api/src/vidyora/modules/practice/schemas.py */
export type Topic = { name: string; right: number; asked: number; weak: boolean };
export type Subject = { id: string; name: string; about: string; topics: Topic[] };
export type Exam = {
  id: string;
  name: string;
  about: string;
  career: string;
  notice: string;
  url: string;
  pass_rule: string;
  parts: { name: string; questions: number; marks: number; minutes: number }[];
};
export type PracticeHome = {
  questions: number;
  minutes: number;
  subjects: Subject[];
  open: { id: string; subject: string } | null;
  past: {
    id: string;
    subject: string;
    finished_at: string;
    right: number;
    total: number;
    marks: number | null;
    out_of: number | null;
  }[];
  exams: Exam[];
};

export type Source = { name: string; url: string };
export type Question = {
  id: string;
  part: number;
  passage: string | null;
  topic: string;
  question: string;
  options: string[];
  chosen: number | null;
  answer: number | null;
  why: string | null;
  source: Source | null;
};
export type Part = {
  name: string;
  questions: number;
  out_of: number;
  right: number | null;
  wrong: number | null;
  marks: number | null;
};
export type PracticeTest = {
  id: string;
  subject: string;
  finished: boolean;
  seconds_left: number | null;
  right: number | null;
  parts: Part[];
  part: number;
  marks: number | null;
  out_of: number | null;
  questions: Question[];
};

export const sum = (numbers: number[]) => numbers.reduce((total, one) => total + one, 0);

/** 125 seconds become "2:05". */
export const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

/** The three topics with the largest share of wrong or empty answers. */
export function toStudyAgain(questions: Question[]): string[] {
  const missed = (name: string) => {
    const asked = questions.filter(({ topic }) => topic === name);
    return asked.filter(({ chosen, answer }) => chosen !== answer).length / asked.length;
  };
  return [...new Set(questions.map(({ topic }) => topic))]
    .filter((name) => missed(name) > 0)
    .sort((one, other) => missed(other) - missed(one))
    .slice(0, 3);
}
