import { day } from "@/features/careers/sources";
import type { EducationLevel } from "@/features/onboarding/profile";
import { daysLeft } from "@/features/plan/plan";

/** The names finish the question "Which of these are true for you?" */
export const GROUPS = {
  girl: "I am a girl or a woman",
  sc: "Scheduled Caste",
  st: "Scheduled Tribe",
  obc: "Backward Class (OBC, EBC or DNT)",
  minority: "Minority community",
  disability: "I have a disability of 40% or more",
  family_loss: "I lost a parent, or a parent is seriously ill or disabled",
  forces: "A parent is or was in the police, armed or railway forces",
  labour: "A parent works in beedi, mines or cinema",
};

export type Group = keyof typeof GROUPS;

/** Must match ScholarshipOutput in apps/api/src/vidyora/modules/scholarships/schemas.py */
export type Scholarship = {
  id: string;
  title: string;
  provider: string;
  levels: EducationLevel[];
  groups: Group[];
  states: string[];
  pays: string;
  income: string | null;
  rules: string[];
  note: string | null;
  closes_on: string | null;
  apply_url: string;
  rules_url: string;
  rules_dated: string | null;
  checked_on: string;
  state: "open" | "unknown" | "closed";
  saved: boolean;
};

export type About = { level: string; state: string; groups: Group[] };

/** Leaves out what cannot fit. An unanswered question never hides anything. */
export const fits = ({ levels, states, groups }: Scholarship, about: About) =>
  (!about.level || levels.some((level) => level === about.level)) &&
  (!about.state || states.length === 0 || states.includes(about.state)) &&
  (about.groups.length === 0 || groups.length === 0 || groups.some((group) => about.groups.includes(group)));

export const daysBetween = (from: string, to: string) => (Date.parse(to) - Date.parse(from)) / 86_400_000;

export function lastDate({ closes_on, state }: Pick<Scholarship, "closes_on" | "state">, today: string) {
  if (!closes_on) return state === "closed" ? "Closed for this year" : "Last date not shown";
  return state === "open"
    ? `Last date: ${day(closes_on)} (${daysLeft(daysBetween(today, closes_on))})`
    : `Closed on ${day(closes_on)}`;
}
