import { day } from "@/features/careers/sources";
import { daysBetween } from "@/features/scholarships/scholarship";

export const TOPICS = {
  exams: "Entrance exams",
  colleges: "Engineering and technical colleges",
  science: "Space and science",
};

/** Must match NewsPage in apps/api/src/vidyora/modules/news/schemas.py */
export type NewsItem = {
  title: string;
  url: string;
  source: string;
  topic: keyof typeof TOPICS;
  day: string;
  for_goal: boolean;
};

export type News = {
  today: string;
  goal: string | null;
  items: NewsItem[];
  sources: { name: string; website: string; read_at: string | null; late: boolean }[];
};

/** "goal" shows news about the exams for the student's goal, a topic its own, and "" everything. */
export function chosen(items: NewsItem[], show: string, words: string) {
  const plain = (text: string) => text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ");
  const wanted = plain(words).trim().split(" ");
  return items.filter(
    (item) =>
      (!show || (show === "goal" ? item.for_goal : item.topic === show)) &&
      wanted.every((word) => plain(item.title).includes(word)),
  );
}

/** The items are newest first, so each day becomes one group. */
export function byDay(items: NewsItem[], today: string) {
  return [...Map.groupBy(items, (item) => item.day)].map(([date, found]) => {
    const ago = daysBetween(date, today);
    return { date, title: ago === 0 ? "Today" : ago === 1 ? "Yesterday" : day(date), items: found };
  });
}
