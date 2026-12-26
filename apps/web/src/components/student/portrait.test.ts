import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { FIELDS } from "./portrait";

const read = (file: string) => JSON.parse(readFileSync(`../api/src/vidyora/modules/${file}`, "utf8"));

test("every department has a picture", () => {
  const all: { field: string }[] = [...read("careers/careers.json").careers, ...read("jobs/jobs.json")];
  expect([...new Set(all.map(({ field }) => field))].filter((field) => !Object.hasOwn(FIELDS, field))).toEqual([]);
});
