/** Must match Entry in apps/api/src/vidyora/modules/resumes/schemas.py */
export type Entry = { what: string; where: string; when: string; details: string };

/** Must match Resume in the same file. */
export type Resume = {
  name: string;
  headline: string;
  phone: string;
  email: string;
  city: string;
  link: string;
  about: string;
  education: Entry[];
  experience: Entry[];
  projects: Entry[];
  skills: string;
  languages: string;
  achievements: string;
};

export type ResumePage = { resume: Resume; saved: boolean };
export type Section = "education" | "experience" | "projects";

// The backend has the same limits.
export const LINE = 120;
export const LINES = 600;
export const MOST_ENTRIES = 6;

export const EMPTY: Entry = { what: "", where: "", when: "", details: "" };

/** One point for each line. People often type or paste their own dash or dot first. */
export const points = (text: string) =>
  text
    .split("\n")
    .map((line) => line.replace(/^\s*[-–•*]\s+/, "").trim())
    .filter(Boolean);

/** "Excel,  Tally,," becomes "Excel, Tally". A new line also starts a new one. */
export const tidyList = (text: string) =>
  text
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean)
    .join(", ");

export const filled = (entries: Entry[]) => entries.filter((entry) => Object.values(entry).some((text) => text.trim()));

/** The browser offers this as the file name. */
export const fileName = (name: string) =>
  `${name
    .trim()
    .replace(/[\\/:*?"<>|.]+/g, " ")
    .trim()} resume`.trim();
