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
  /** Pages of a PDF that came with the question. */
  pdf: ShownPages | null;
  /** The numbers of the photos that came with it. */
  photos: number[];
};
export type ShownPages = { pdf_id: string; title: string; pages: number[] };

/** Must match MOST_PAGES in the same file. */
export const MOST_PAGES = 5;
export const MOST_PHOTOS = MOST_PAGES;
/** What a photo without words asks. */
export const PHOTO_QUESTION = "Help me with this photo";
/** Pictures of pages, ready to be sent. The title stays here. */
export type PagesToSend = { pdf_id: string; title: string; pages: { page: number; picture: string }[] };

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
  agreed_to_pdf_pages: boolean;
  agreed_to_photos: boolean;
  about_you: { label: string; value: string }[];
  settings: { way: Way | null; share_results: boolean; notes: string[] };
  chats: { id: string; title: string; updated_at: string }[];
};

export const PAGE_IDEAS = [
  "Explain this in simple words",
  "Make short revision notes from this",
  "Ask me five questions about this",
];

export const IDEAS = [
  "Teach me quadratic equations step by step",
  "Make a weekly plan that fits my study time",
  "How can I get better at what I find difficult?",
];
