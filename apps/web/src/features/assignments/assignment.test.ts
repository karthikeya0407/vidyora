import { expect, test } from "vitest";
import { countWords, lengthAdvice } from "./assignment";

test("words are counted as a reader would", () => {
  expect(countWords(" \n ")).toBe(0);
  expect(countWords("  Dear Sir,\n\nI am  writing. ")).toBe(5);
});

test("the length advice changes at the limits", () => {
  const advice = (count: number) => lengthAdvice(count, [100, 150]);
  expect(advice(0)).toBe("Aim for 100 to 150 words.");
  expect(advice(99)).toBe("About 1 more to reach 100.");
  expect(advice(100)).toBe("A good length.");
  expect(advice(150)).toBe("A good length.");
  expect(advice(151)).toMatch(/^1 over 150/);
});
