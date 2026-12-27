import { expect, test } from "vitest";
import { byDay, chosen, type NewsItem } from "./news";

const make = (change: Partial<NewsItem>) =>
  ({ title: "NEET (UG) dates", topic: "exams", day: "2026-12-27", for_goal: true, ...change }) as NewsItem;
const items = [
  make({}),
  make({ title: "UGC-NET answer key", for_goal: false, day: "2026-12-26" }),
  make({ title: "Rover news", topic: "science", for_goal: false, day: "2026-12-20" }),
];

test("students see news for their goal, one topic, or all", () => {
  expect(chosen(items, "", "")).toHaveLength(3);
  expect(chosen(items, "goal", "")).toEqual([items[0]]);
  expect(chosen(items, "science", "")).toEqual([items[2]]);
});

test("search forgives brackets, dashes and capitals", () => {
  expect(chosen(items, "", "neet ug")).toEqual([items[0]]);
  expect(chosen(items, "", "ugc net")).toEqual([items[1]]);
  expect(chosen(items, "", "  ")).toHaveLength(3);
  expect(chosen(items, "science", "neet")).toEqual([]);
});

test("each day has a plain name", () => {
  expect(byDay(items, "2026-12-27").map(({ title }) => title)).toEqual(["Today", "Yesterday", "20 December 2026"]);
});
