import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };

test("a student sees the exams for their goal and adds one to the plan", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/ias-officer/goal", { headers });
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Exams", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Exam calendar" })).toBeVisible();
  await expect(field(page, "Which exams?")).toHaveValue("goal");
  const named = (name: string | RegExp) => page.getByRole("heading", { level: 3, name });
  await expect(named("Civil Services Preliminary Exam 2027")).toBeVisible();
  await expect(named(/JEE Main/)).toHaveCount(0);
  await expectGoodPage(page);

  await page.getByRole("button", { name: /^Add to my plan.*Main Exam/ }).click();
  await expect(page.getByText("In your plan. It uses the first exam day.")).toBeVisible();

  // The plan holds one exam, so the calendar asks before replacing it.
  await page.getByRole("button", { name: /^Add to my plan.*Preliminary/ }).click();
  await expect(page.getByText(/This will replace Civil Services Main Exam 2027/)).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Keep my exam" }).click();
  await page.getByRole("button", { name: /^Add to my plan.*Preliminary/ }).click();
  await page.getByRole("button", { name: "Replace it" }).click();
  await expect(page.getByRole("button", { name: /^Add to my plan.*Main Exam/ })).toBeVisible();

  await field(page, "Which exams?").selectOption({ label: "Medicine and health" });
  await expect(named("NEET UG 2027")).toBeVisible();
  await field(page, "Which exams?").selectOption({ label: "All exams" });
  await expect(page.getByRole("status").filter({ hasText: /^36 exams/ })).toBeVisible();
  await expectGoodPage(page);

  await field(page, "Which exams?").selectOption({ label: "For my goal: IAS officer" });
  await page.getByRole("link", { name: "Open your plan" }).click();
  await expect(page.getByText("Civil Services Preliminary Exam 2027, Sunday, 23 May 2027.")).toBeVisible();
});
