import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };

test.beforeEach(async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const { practice } = await (await page.request.get("/api/advice")).json();
  test.skip(!practice, "A real AI is connected. These tests must never spend money.");
});

test("a student turns on advice, asks about a step and turns it off again", async ({ page }) => {
  await page.request.post("/api/careers/doctor/goal", { headers });
  await page.goto("/roadmap");
  await page.getByRole("link", { name: /Explain this step.*Qualify in NEET-UG/ }).click();
  await expect(page.getByRole("heading", { name: "Before you start" })).toBeVisible();
  await expect(page.getByText("Practice mode.")).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "I agree, turn on AI advice" }).click();

  await expect(field(page, "Your question")).toHaveValue(/simple words: Qualify in NEET-UG/);
  await expect(page.getByText("10 of 10 questions left today")).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByText("Your answer is below.")).toBeVisible();
  await expect(page.getByText("Practice answer, not from an AI")).toBeVisible();
  await expect(page.getByRole("link", { name: /opens in a new tab/ }).filter({ visible: true })).toBeVisible();
  await expect(page.getByText("9 of 10 questions left today")).toBeVisible();
  await expect(field(page, "Your question")).toHaveValue("");

  await page.getByText("What the AI is told about you").click();
  await expect(page.getByRole("definition").filter({ hasText: "Doctor" })).toBeVisible();
  await expectGoodPage(page);

  await page.getByRole("button", { name: "Turn off AI advice" }).click();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Turn off and delete" }).click();
  await expect(page.getByRole("heading", { name: "Before you start" })).toBeVisible();
  await expect(page.getByText("Practice answer, not from an AI")).toHaveCount(0);
});

test("a failed question is not lost, and advice needs a roadmap", async ({ page }) => {
  await page.request.post("/api/advice/turn-on", { headers });
  await page.goto("/advice");
  await expect(page.getByText("choose a career that has one first")).toBeVisible();
  await expectGoodPage(page);

  await page.request.post("/api/careers/doctor/goal", { headers });
  await page.goto("/advice");
  await page.getByRole("button", { name: "Make a weekly plan" }).click();
  await page.route("**/api/advice/questions", (route) => route.abort());
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(field(page, "Your question")).toHaveValue(/weekly plan/);
});
