import { expect, test } from "vitest";
import { inPageOrder, megabytes, nearestPage } from "./pdf";

test("file sizes are easy to read", () => {
  expect([0, 900, 1.26 * 1024 * 1024, 100 * 1024 * 1024].map(megabytes)).toEqual(["0 MB", "less than 0.1 MB", "1.3 MB", "100 MB"]);
});

test("a typed page always becomes one that exists", () => {
  expect(["7", "0", "-3", "99", "2.6", "", " ", "abc"].map((typed) => nearestPage(typed, 12))).toEqual([7, 1, 1, 12, 3, null, null, null]);
});

test("notes follow the pages, oldest first on the same page", () => {
  const notes = [3, 1, 3].map((page, index) => ({ id: String(index), page, text: "" }));
  expect(inPageOrder(notes).map(({ id }) => id)).toEqual(["1", "0", "2"]);
});
