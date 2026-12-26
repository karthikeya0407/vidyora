import type { Source } from "@/features/practice/practice";

export type Task = {
  id: string;
  kind: string;
  title: string;
  task: string;
  passage: string | null;
  /** The fewest and the most words. */
  words: [number, number];
  minutes: number;
  hints: string[];
  checks: string[];
};
export type PastWriting = { id: string; title: string; handed_in_at: string; words: number; has_feedback: boolean };
export type Kind = {
  id: string;
  name: string;
  about: string;
  used_in: string;
  sources: Source[];
  tasks: (Pick<Task, "id" | "title" | "words" | "minutes"> & { has_draft: boolean; times_handed_in: number })[];
};
export type AssignmentsHome = { kinds: Kind[]; past: PastWriting[] };
/** The id is empty until something is saved. */
export type Draft = { id: string | null } & Written;
export type Written = { text: string; checks: string[] };
export type TaskPage = { task: Task; draft: Draft; past: PastWriting[] };
export type Feedback = { text: string; practice: boolean; finished: boolean };
export type Writing = {
  id: string;
  task: Task;
  text: string;
  words: number;
  checks: string[];
  handed_in_at: string;
  feedback: Feedback | null;
  has_draft: boolean;
  ai: { available: boolean; practice: boolean; agreed: boolean; company: string };
};

export const countWords = (text: string) => text.trim().split(/\s+/).filter(Boolean).length;

/** Says how the length fits. It is advice, so students can always hand in. */
export function lengthAdvice(count: number, [fewest, most]: [number, number]) {
  if (count === 0) return `Aim for ${fewest} to ${most} words.`;
  if (count < fewest) return `About ${fewest - count} more to reach ${fewest}.`;
  if (count > most) return `${count - most} over ${most}. Try to cut the weakest ones.`;
  return "A good length.";
}
