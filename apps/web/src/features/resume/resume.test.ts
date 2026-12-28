import { expect, test } from "vitest";
import { EMPTY, fileName, filled, points, tidyList } from "./resume";

test("each line is one point, without the dash someone typed", () => {
  expect(points("- Served customers\n\n • Kept the accounts\nScored 9.1\n-5 degrees")).toEqual([
    "Served customers",
    "Kept the accounts",
    "Scored 9.1",
    "-5 degrees",
  ]);
  expect(points(" \n")).toEqual([]);
});

test("lists lose empty places", () => {
  expect(tidyList("Excel,  Tally,,\nTyping, ")).toBe("Excel, Tally, Typing");
});

test("an entry with only spaces is not shown", () => {
  expect(filled([EMPTY, { ...EMPTY, what: "  " }, { ...EMPTY, when: "2026" }])).toHaveLength(1);
});

test("the file name has no characters Windows refuses", () => {
  expect(fileName("K. Asha / Rao")).toBe("K  Asha   Rao resume");
  expect(fileName("आशा")).toBe("आशा resume");
});
