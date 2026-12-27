import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };

test("a student finds out how to get a college seat after an exam", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/doctor/goal", { headers });
  await page.goto("/exams");
  await page.getByRole("link", { name: /^College admissions/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: "College admissions" })).toBeVisible();
  const forGoal = page.getByRole("region", { name: "For your goal: Doctor" });
  await expect(forGoal.getByRole("listitem")).toHaveCount(2);
  await expect(page.getByRole("region", { name: "Other guides" }).getByRole("listitem")).toHaveCount(6);
  await expectGoodPage(page);

  await forGoal.getByRole("link", { name: /^Medical, dental/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: /^Medical, dental/ })).toBeVisible();
  await expect(page.getByRole("region", { name: "Fees in 2026" })).toContainText("₹2,00,000");
  await expect(page.getByRole("region", { name: "What we don’t know" })).toContainText("The dates.");
  await expectGoodPage(page);

  // An exam leads straight to its guide, and old dates are clearly old.
  await page.goto("/exams");
  await field(page, "Which exams?").selectOption({ label: "All exams" });
  await page.getByRole("link", { name: "IITs, NITs and IIITs" }).filter({ visible: true }).first().click();
  await expect(page.getByRole("region", { name: "Old dates, from the 2026 admissions" })).toContainText(
    "These dates are over.",
  );
  await expectGoodPage(page);
});

test("an unknown guide is not found", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/admissions/nothing");
  await expect(page.getByRole("heading", { name: "We don’t have this page" })).toBeVisible();
});
