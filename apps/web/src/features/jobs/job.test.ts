import { expect, test } from "vitest";
import { count, readChoices, toQuery } from "./job";

test("odd addresses count as nothing chosen", () => {
  const nothing = { q: "", field: "", education: "", page: 1 };
  expect(readChoices({})).toEqual(nothing);
  expect(readChoices({ q: ["a", "b"], education: "9", page: "-3" })).toEqual(nothing);
  expect(readChoices({ education: "toString", page: "1.5" })).toEqual(nothing);
});

test("choices survive the trip to an address and back", () => {
  const choices = { q: "air & space", field: "Health", education: "4", page: 3 };
  expect(readChoices(Object.fromEntries(new URLSearchParams(toQuery(choices))))).toEqual(choices);
  expect(toQuery(readChoices({}))).toBe("");
});

test("counts read naturally", () => {
  expect([count(1, "job", "jobs"), count(0, "job", "jobs"), count(1929, "job", "jobs")]).toEqual([
    "1 job",
    "0 jobs",
    "1,929 jobs",
  ]);
});
