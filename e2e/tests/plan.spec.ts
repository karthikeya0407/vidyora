import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const EVERY_DAY = [1, 2, 3, 4, 5, 6, 7];
const tasks = (page: Page) => page.getByRole("listitem").filter({ has: page.getByRole("checkbox") });

async function answer(page: Page, study_days: number[], daily_minutes: number) {
  for (const id of ["place", "studies", "goal", "skills", "learning"]) {
    await page.request.post("/api/profile/skip", { headers, data: { step: id } });
  }
  await page.request.put("/api/profile/time", { headers, data: { study_days, daily_minutes, study_time: null } });
}

test("a student follows today's plan, moves a task and takes a break", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await answer(page, EVERY_DAY, 60);
  await page.request.post("/api/careers/bank-officer/goal", { headers });
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Today", exact: true })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: "Open your plan" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "What to do today" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "1 hour to go" })).toBeVisible();
  const count = await tasks(page).count();
  expect(count).toBeGreaterThan(1);
  await expectGoodPage(page);

  const first = tasks(page).first().getByRole("checkbox");
  await first.check();
  await expect(page.getByRole("heading", { name: "1 hour to go" })).toHaveCount(0);
  await expect(page.getByText(/You finished tasks worth [1-9]/)).toBeVisible();
  await page.reload();
  await expect(first).toBeChecked();

  await page.getByRole("button", { name: /^Move to/ }).first().click();
  await expect(tasks(page)).toHaveCount(count - 1);
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
  await expectGoodPage(page);

  await page.getByRole("button", { name: "3 days" }).click();
  await expect(page.getByRole("heading", { name: "You are on a break" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "End the break now" }).click();
  await expect(tasks(page).first()).toBeVisible();
});

test("a tick goes back if saving fails, and a rest day stays free", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await answer(page, EVERY_DAY, 30);
  await page.goto("/plan");
  await expect(page.getByRole("heading", { name: "Your plan needs a goal" })).toBeVisible();
  await expectGoodPage(page);
  await page.route("**/api/plan/tasks/**", (route) => route.abort());
  await tasks(page).first().getByRole("checkbox").click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(tasks(page).first().getByRole("checkbox")).not.toBeChecked();
  await page.unroute("**/api/plan/tasks/**");

  await page.getByRole("button", { name: "1 week" }).click();
  await expect(page.getByRole("heading", { name: "You are on a break" })).toBeVisible();
  const { today } = await (await page.request.get("/api/plan")).json();
  const other = (new Date(today).getUTCDay() + 1) % 7 || 7; // tomorrow, where Monday is 1
  await answer(page, [other], 30);
  await page.getByRole("button", { name: "End the break now" }).click();
  await expect(page.getByRole("heading", { name: "Today is a rest day" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Study today anyway" }).click();
  await expect(tasks(page).first()).toBeVisible();
});

test.describe("outside India", () => {
  test.use({ timezoneId: "Pacific/Kiritimati" });
  test("the plan uses the student's own date", async ({ page, request }) => {
    await logInAsNewStudent(page, request);
    await page.goto("/plan");
    const here = await page.evaluate(() => new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long" }));
    await expect(page.getByText(here).first()).toBeVisible();
  });
});
