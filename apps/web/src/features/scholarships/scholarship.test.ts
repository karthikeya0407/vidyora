import { expect, test } from "vitest";
import { daysBetween, fits, type Scholarship, lastDate } from "./scholarship";

const make = (change: Partial<Scholarship>) =>
  ({ levels: ["undergraduate"], states: [], groups: [], ...change }) as unknown as Scholarship;
const nobody = { level: "", state: "", groups: [] };

test("nothing is hidden until a student answers", () => {
  expect(fits(make({ groups: ["sc"], states: ["Telangana"] }), nobody)).toBe(true);
});

test("the wrong level or state is left out", () => {
  expect(fits(make({}), { ...nobody, level: "secondary" })).toBe(false);
  expect(fits(make({}), { ...nobody, level: "undergraduate", state: "Kerala" })).toBe(true);
  expect(fits(make({ states: ["Telangana"] }), { ...nobody, state: "Kerala" })).toBe(false);
  expect(fits(make({ states: ["Telangana"] }), { ...nobody, state: "Telangana" })).toBe(true);
});

test("one matching group is enough, and those for everyone always stay", () => {
  expect(fits(make({ groups: ["sc", "st"] }), { ...nobody, groups: ["girl", "st"] })).toBe(true);
  expect(fits(make({ groups: ["sc", "st"] }), { ...nobody, groups: ["girl"] })).toBe(false);
  expect(fits(make({}), { ...nobody, groups: ["girl"] })).toBe(true);
});

test("days are counted between dates", () => {
  expect(daysBetween("2026-12-26", "2027-01-01")).toBe(6);
});

test("the last date is said in plain words", () => {
  const today = "2026-12-27";
  expect(lastDate({ closes_on: "2026-12-28", state: "open" }, today)).toBe("Last date: 28 December 2026 (tomorrow)");
  expect(lastDate({ closes_on: "2026-12-26", state: "closed" }, today)).toBe("Closed on 26 December 2026");
  expect(lastDate({ closes_on: null, state: "closed" }, today)).toBe("Closed for this year");
  expect(lastDate({ closes_on: null, state: "unknown" }, today)).toBe("Last date not shown");
});
