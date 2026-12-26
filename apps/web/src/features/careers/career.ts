export type CareerSummary = { slug: string; title: string; field: string; summary: string };

/** Must match CareerOutput in apps/api/src/vidyora/modules/careers/schemas.py */
export type Career = CareerSummary & {
  tasks: string[];
  not_confirmed: string[];
  facts: Fact[];
};

export type Fact = {
  key: string;
  country_code: string;
  heading: string;
  detail: string;
  status: "official" | "trusted" | "ai_suggestion" | "unverified";
  source: { publisher: string; title: string; url: string; dated: string | null; checked_on: string } | null;
};

export const STATUS_NAMES: Record<Fact["status"], string> = {
  official: "Official source",
  trusted: "Trusted source",
  ai_suggestion: "Suggested by AI, not checked",
  unverified: "Not checked",
};
