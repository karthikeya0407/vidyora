export const KINDS = {
  textbook: "Textbooks",
  course: "Courses",
  video: "Videos",
  practice: "Practice and past papers",
  syllabus: "Exam syllabuses",
  lab: "Virtual labs",
  guide: "Reference guides",
};

export type Kind = keyof typeof KINDS;

/** Must match ResourceOutput in apps/api/src/vidyora/modules/library/schemas.py */
export type Resource = {
  id: string;
  title: string;
  publisher: string;
  url: string;
  kind: Kind;
  about: string;
  subjects: string[];
  note: string | null;
  checked_on: string;
  steps: string[];
  saved: boolean;
};

/**
 * The address of YouTube's player with fewer cookies. Null for an address we don't know, so nothing
 * else can ever be shown in its place. "rel=0" keeps later suggestions on the same channel.
 */
export function playerOf(url: string) {
  const [, video, list] =
    url.match(/^https:\/\/www\.youtube\.com\/(?:watch\?v=([\w-]{11})|playlist\?list=([\w-]{12,50}))$/) ?? [];
  if (!video && !list) return null;
  return `https://www.youtube-nocookie.com/embed/${video ? `${video}?` : `videoseries?list=${list}&`}autoplay=1&rel=0`;
}

type Typed = string | string[] | undefined;
export type LearnSearch = { q?: Typed; kind?: Typed; career?: Typed; saved?: Typed };

const one = (value: Typed) => (typeof value === "string" ? value : "");

/** Turns the page address into choices, ignoring anything we don't offer. Without a career in it, the goal is used. */
export function readChoices(search: LearnSearch, careers: string[], goal: string | null) {
  const kind = one(search.kind);
  const career = search.career === undefined ? (goal ?? "") : one(search.career);
  return {
    q: one(search.q).trim().slice(0, 100),
    kind: Object.hasOwn(KINDS, kind) ? (kind as Kind) : ("" as const),
    career: careers.includes(career) ? career : "",
    saved: one(search.saved) === "yes",
  };
}

/** The question for the backend: only what was chosen. */
export function toQuery({ q, kind, career, saved }: ReturnType<typeof readChoices>) {
  const query = new URLSearchParams();
  if (q) query.set("q", q);
  if (kind) query.set("kind", kind);
  if (career) query.set("career", career);
  if (saved) query.set("saved", "true");
  return query.toString();
}
