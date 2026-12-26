import { expect, test } from "vitest";
import { daysLeft, duration, fullDay, weekday } from "./plan";

test("times are written in words", () => {
  expect([0, 1, 45, 60, 135].map(duration)).toEqual([
    "0 minutes",
    "1 minute",
    "45 minutes",
    "1 hour",
    "2 hours 15 minutes",
  ]);
});

test("an exam is today, tomorrow or in some days", () => {
  expect([0, 1, 2].map(daysLeft)).toEqual(["today", "tomorrow", "in 2 days"]);
});

test("a day keeps its name in every time zone", () => {
  expect(weekday("2026-12-28")).toBe("Monday");
  expect(fullDay("2026-12-28")).toMatch(/Monday,? 28 December/);
});
