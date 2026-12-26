export type PlanTask = {
  id: string;
  title: string;
  detail: string;
  link: string;
  minutes: number;
  moved: boolean;
  done: boolean;
  /** True if the student wrote it. */
  own: boolean;
  day: string;
};

/** Must match PlanOutput in apps/api/src/vidyora/modules/planner/schemas.py */
export type Plan = {
  today: string;
  state: "study" | "rest" | "break" | "exam";
  tasks: PlanTask[];
  coming: PlanTask[];
  lighter: boolean;
  next_day: string;
  back_on: string | null;
  minutes: number;
  time_guessed: boolean;
  has_roadmap: boolean;
  first: "goal" | "weak" | "reading" | null;
  exam: { name: string; day: string; days_left: number } | null;
  week: { day: string; study: boolean; planned: number; done: number }[];
  last_week: number;
};

/** "45 minutes", "1 hour" or "2 hours 15 minutes" */
export function duration(minutes: number) {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  const parts = [];
  if (hours) parts.push(`${hours} ${hours === 1 ? "hour" : "hours"}`);
  if (rest || !hours) parts.push(`${rest} ${rest === 1 ? "minute" : "minutes"}`);
  return parts.join(" ");
}

/** A date without a time, so no time zone may change it. */
const write = (day: string, options: Intl.DateTimeFormatOptions) =>
  new Date(day).toLocaleDateString("en-IN", { ...options, timeZone: "UTC" });

export const weekday = (day: string, length: "long" | "short" = "long") => write(day, { weekday: length });
export const fullDay = (day: string) => write(day, { weekday: "long", day: "numeric", month: "long" });

export const fullDate = (day: string) =>
  write(day, { weekday: "long", day: "numeric", month: "long", year: "numeric" });

export const daysLeft = (days: number) => (days === 0 ? "today" : days === 1 ? "tomorrow" : `in ${days} days`);

export const tasksText = (count: number) => `${count} ${count === 1 ? "task" : "tasks"}`;

export const minutesOf = (tasks: PlanTask[]) => tasks.reduce((sum, { minutes }) => sum + minutes, 0);
