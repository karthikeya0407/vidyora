import type { Fact } from "@/features/careers/career";

export type AdviceEntry = {
  id: string;
  question: string;
  answer: string;
  practice: boolean;
  created_at: string;
  facts: Fact[];
};

/** Must match AdviceOutput in apps/api/src/vidyora/modules/advice/schemas.py */
export type Advice = {
  available: boolean;
  practice: boolean;
  company: string;
  agreed: boolean;
  questions_a_day: number;
  left_today: number;
  about_you: { label: string; value: string }[];
  entries: AdviceEntry[];
};
