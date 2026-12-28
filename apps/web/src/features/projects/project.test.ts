import { expect, test } from "vitest";
import { groups, sizeText, type ListedProject } from "./project";

const one = (id: string, part: Partial<ListedProject> = {}): ListedProject => ({
  id,
  title: id,
  size: "small",
  hours: 3,
  summary: "",
  for_goal: false,
  steps: 5,
  steps_done: null,
  finished_at: null,
  ...part,
});

test("each project is in one group only", () => {
  const { started, finished, forGoal, others } = groups([
    one("a", { for_goal: true }),
    one("b", { for_goal: true, steps_done: 0 }),
    one("c", { steps_done: 5, finished_at: "2026-12-28T10:00:00Z" }),
    one("d"),
  ]);
  expect([started, finished, forGoal, others].map((group) => group.map(({ id }) => id))).toEqual([
    ["b"],
    ["c"],
    ["a"],
    ["d"],
  ]);
});

test("the size says how long it takes", () => {
  expect(sizeText({ size: "large", hours: 20 })).toBe("Large, about 20 hours");
});
