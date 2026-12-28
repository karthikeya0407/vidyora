/** Must match apps/api/src/vidyora/modules/projects/schemas.py */
export type Size = "small" | "medium" | "large";

export type ListedProject = {
  id: string;
  title: string;
  size: Size;
  hours: number;
  summary: string;
  for_goal: boolean;
  steps: number;
  steps_done: number | null;
  finished_at: string | null;
};

export type ProjectsPage = { goal: string | null; projects: ListedProject[] };

export type Work = { steps: string[]; result: string; link: string };

export type ProjectPage = {
  project: {
    id: string;
    title: string;
    size: Size;
    hours: number;
    summary: string;
    learn: string[];
    need: string[];
    steps: { key: string; title: string; how: string }[];
    checks: string[];
    careful: string | null;
  };
  work: (Work & { started_at: string; finished_at: string | null }) | null;
  in_resume: boolean;
};

const SIZES: Record<Size, string> = { small: "Small", medium: "Medium", large: "Large" };

export const sizeText = ({ size, hours }: { size: Size; hours: number }) => `${SIZES[size]}, about ${hours} hours`;

/** Each project appears once. Work the student started matters more than what fits the goal. */
export function groups(projects: ListedProject[]) {
  const started = projects.filter((one) => one.steps_done !== null && !one.finished_at);
  const finished = projects.filter((one) => one.finished_at);
  const fresh = projects.filter((one) => one.steps_done === null);
  return {
    started,
    finished,
    forGoal: fresh.filter((one) => one.for_goal),
    others: fresh.filter((one) => !one.for_goal),
  };
}
