import { expect, test } from "vitest";
import { tipFor } from "./tips";

test("each day of the week has its own tip", () => {
  const days = ["2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"];
  expect(new Set(days.map(tipFor)).size).toBe(7);
  expect(tipFor("2026-12-27")).toMatch(/^Look back at the week/);
});
