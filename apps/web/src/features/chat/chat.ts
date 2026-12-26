import type { Fact } from "@/features/careers/career";

export type ChatTurn = {
  id: string;
  question: string;
  answer: string;
  practice: boolean;
  finished: boolean;
  facts: (Fact & { career: string })[];
};

/** Must match ChatOutput in apps/api/src/vidyora/modules/chat/schemas.py */
export type Chat = { id: string; title: string; turns: ChatTurn[] };

/** Must match ChatHome in the same file. */
export type ChatHome = {
  available: boolean;
  practice: boolean;
  company: string;
  agreed: boolean;
  messages_a_day: number;
  left_today: number;
  about_you: { label: string; value: string }[];
  chats: { id: string; title: string; updated_at: string }[];
};

export const IDEAS = [
  "Teach me quadratic equations step by step",
  "Make a weekly plan that fits my study time",
  "How can I get better at what I find difficult?",
];
