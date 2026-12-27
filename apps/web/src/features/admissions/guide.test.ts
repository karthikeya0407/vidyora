import { expect, test } from "vitest";
import { grouped, rupees, type Guide } from "./guide";

const make = (id: string, careers: string[]) => ({ id, careers }) as Guide;
const guides = [make("josaa", ["architect"]), make("mcc", ["doctor"])];

test("the guides for the goal come first, and no guide is hidden", () => {
  const [first, second] = grouped({ goal: "Doctor", career: "doctor", guides });
  expect(first).toMatchObject({ title: "For your goal: Doctor", guides: [{ id: "mcc" }] });
  expect(second.guides).toEqual([guides[0]]);
});

test("without a guide for the goal there is one list", () => {
  for (const career of [null, "pilot"])
    expect(grouped({ goal: career, career, guides })).toEqual([{ id: "all", title: "All guides", guides }]);
});

test("money is written the Indian way", () => {
  expect(rupees(200000)).toBe("₹2,00,000");
  expect(rupees(0)).toBe("Free");
});
