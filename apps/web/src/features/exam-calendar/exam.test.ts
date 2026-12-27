import { expect, test } from "vitest";
import { applying, chosen, examDays, type Exam } from "./exam";

const make = (change: Partial<Exam>) =>
  ({
    state: "open",
    subjects: ["health"],
    careers: ["doctor"],
    opens_on: "2027-01-05",
    closes_on: "2027-02-03",
    late_until: "2027-02-07",
    starts_on: "2027-04-02",
    ends_on: null,
    days: null,
    ...change,
  }) as Exam;

test("students see all exams, those for their goal, or one subject", () => {
  const exams = [make({}), make({ subjects: ["law", "business"], careers: [] })];
  expect(chosen(exams, "", null)).toHaveLength(2);
  expect(chosen(exams, "goal", "doctor")).toEqual([exams[0]]);
  expect(chosen(exams, "goal", null)).toEqual([]);
  expect(chosen(exams, "business", "doctor")).toEqual([exams[1]]);
});

test("the last date is the normal one until it has passed, then the one with a late fee", () => {
  expect(applying(make({}), "2027-02-03")).toBe("Apply by 3 February 2027.");
  expect(applying(make({}), "2027-02-04")).toBe("Apply by 7 February 2027, with a late fee.");
  expect(applying(make({ state: "later" }), "2027-01-01")).toBe("Apply from 5 January 2027 to 3 February 2027.");
  expect(applying(make({ state: "later", opens_on: null }), "2027-01-01")).toMatch(/not known yet/);
  expect(applying(make({ state: "waiting" }), "2027-01-01")).toBeNull();
});

test("exam days are written out, and a missing date is said plainly", () => {
  expect(examDays(make({}))).toBe("2 April 2027");
  expect(examDays(make({ ends_on: "2027-04-07" }))).toBe("2 April 2027 to 7 April 2027");
  expect(examDays(make({ days: "Two days" }))).toBe("Two days");
  expect(examDays(make({ starts_on: null }))).toBe("Date not announced");
});
