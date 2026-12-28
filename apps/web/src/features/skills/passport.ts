import type { Profile } from "@/features/onboarding/profile";

export type Level = "starting" | "growing" | "strong";

export const LEVELS: Record<Level, { name: string; about: string; bars: number }> = {
  starting: { name: "Starting", about: "Fewer than 60% right", bars: 1 },
  growing: { name: "Growing", about: "60% to 79% right", bars: 2 },
  strong: { name: "Strong", about: "80% or more right", bars: 3 },
};

export type Result = { test: string; name: string; finished_at: string; right: number; asked: number };

/** Must match SkillOutput in apps/api/src/vidyora/modules/skills/schemas.py */
export type Skill = {
  id: string;
  name: string;
  level: Level | null;
  right: number;
  asked: number;
  still_needed: number;
  exam: string | null;
  topics: { name: string; right: number; asked: number; weak: boolean }[];
  results: Result[];
  first: Result | null;
  next: { title: string; link: string };
};

export type Passport = {
  enough_answers: number;
  skills: Skill[];
  writing: {
    id: string;
    name: string;
    for_goal: boolean;
    pieces: { id: string; title: string; handed_in_at: string; words: number; asked_words: [number, number] }[];
  }[];
  projects: { id: string; title: string; practised: string[]; finished_at: string }[];
  careers: { slug: string; title: string; steps: { heading: string; done_at: string }[] }[];
  told_us: Profile["skills"]["skills"];
};

/** The proof in one sentence. */
export function proof({ asked, right, level, still_needed }: Skill) {
  if (!asked) return `Answer ${still_needed} questions in practice tests to see your level.`;
  const answers = `${right} of ${asked} right in your last tests.`;
  return level ? answers : `${answers} Answer ${still_needed} more to see your level.`;
}
