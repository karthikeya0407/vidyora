export type JobSummary = {
  slug: string;
  title: string;
  field: string;
  education: Education | null;
  known_as: string | null;
};
export type Education = 2 | 3 | 4 | 5;

/** Must match JobOutput and JobResults in apps/api/src/vidyora/modules/jobs/schemas.py */
export type Job = JobSummary & { code: string; summary: string; tasks: string[] };
export type JobResults = {
  total: number;
  pages: number;
  jobs: JobSummary[];
  fields: { name: string; jobs: number }[];
  corrected: string | null;
  elsewhere: number;
};

/** Our short words for O*NET's job zones: https://www.onetonline.org/help/online/zones */
export const EDUCATION: Record<Education, { short: string; long: string }> = {
  2: {
    short: "School, then training at work",
    long: "Usually finishing secondary school, though some of these jobs don’t ask for it. Training at work takes from a few days to a year.",
  },
  3: {
    short: "Vocational training or a short degree",
    long: "Mostly vocational training, an apprenticeship or a two-year degree, with one or two years of training at work.",
  },
  4: {
    short: "Bachelor’s degree",
    long: "Mostly a four-year bachelor’s degree, though some of these jobs don’t ask for one. Several years of related experience often help.",
  },
  5: {
    short: "Postgraduate degree",
    long: "Mostly study after a first degree, such as a master’s, a doctorate or a professional degree in medicine or law.",
  },
};

export type CareerSearch = {
  q?: string | string[];
  field?: string | string[];
  education?: string | string[];
  page?: string | string[];
};
export type Choices = { q: string; field: string; education: string; page: number };

/** Reads the address of the careers page. Anything odd in it counts as not chosen. */
export function readChoices(search: CareerSearch): Choices {
  const text = (value?: string | string[]) => (typeof value === "string" ? value.trim() : "");
  const page = Number(text(search.page));
  return {
    q: text(search.q).slice(0, 100),
    field: text(search.field).slice(0, 60),
    education: Object.hasOwn(EDUCATION, text(search.education)) ? text(search.education) : "",
    page: Number.isInteger(page) && page >= 1 && page <= 1000 ? page : 1,
  };
}

/** The other way round: an address without the choices that were not made. */
export function toQuery({ q, field, education, page }: Choices): string {
  const chosen = { q, field, education, page: page > 1 ? String(page) : "" };
  return new URLSearchParams(Object.entries(chosen).filter(([, value]) => value)).toString();
}

export const count = (number: number, one: string, many: string) =>
  `${number.toLocaleString("en-IN")} ${number === 1 ? one : many}`;
