import type { Fact } from "@/features/careers/career";

export type ChatTurn = {
  id: string;
  question: string;
  answer: string;
  practice: boolean;
  finished: boolean;
  stopped: boolean;
  helpful: boolean | null;
  facts: (Fact & { career: string })[];
};

/** Must match ChatOutput in apps/api/src/vidyora/modules/chat/schemas.py */
export type Chat = { id: string; title: string; turns: ChatTurn[] };

/** Ways of explaining. The ids must match Way in the same file, and "" lets the AI choose. */
export const WAYS = [
  ["", "The way that fits"],
  ["simple", "Very simply"],
  ["detailed", "In more depth"],
  ["steps", "Step by step"],
  ["examples", "With everyday examples"],
  ["exam", "As an exam answer"],
  ["notes", "As short revision notes"],
  ["check", "Then ask me a question"],
] as const;
export type Way = Exclude<(typeof WAYS)[number][0], "">;

/** Must match ChatHome in the same file. */
export type ChatHome = {
  available: boolean;
  practice: boolean;
  company: string;
  agreed: boolean;
  about_you: { label: string; value: string }[];
  settings: { way: Way | null; share_results: boolean; notes: string[] };
  chats: { id: string; title: string; updated_at: string }[];
};

export const IDEAS = [
  "Teach me quadratic equations step by step",
  "Make a weekly plan that fits my study time",
  "How can I get better at what I find difficult?",
];
