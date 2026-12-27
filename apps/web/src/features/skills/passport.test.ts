import { expect, test } from "vitest";
import { proof, type Skill } from "./passport";

const make = (change: Partial<Skill>) => ({ asked: 0, right: 0, level: null, still_needed: 20, ...change }) as Skill;

test("the proof says how much is known and what is missing", () => {
  expect(proof(make({}))).toBe("Answer 20 questions in practice tests to see your level.");
  expect(proof(make({ asked: 10, right: 7, still_needed: 10 }))).toBe(
    "7 of 10 right in your last tests. Answer 10 more to see your level.",
  );
  expect(proof(make({ asked: 20, right: 16, level: "strong", still_needed: 0 }))).toBe(
    "16 of 20 right in your last tests.",
  );
});
