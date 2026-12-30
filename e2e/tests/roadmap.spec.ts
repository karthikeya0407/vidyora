import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, logInAsNewStudent, openFromMenu } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const step = (page: Page, name: string) => page.getByRole("listitem").filter({ has: page.getByRole("heading", { name }) });

test("a student follows the roadmap, and the dashboard shows what comes next", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  for (const id of ["place", "studies", "goal", "skills", "learning", "time"]) {
    await page.request.post("/api/profile/skip", { headers, data: { step: id } });
  }
  await page.goto("/roadmap");
  await expect(page.getByRole("heading", { name: "Your roadmap starts with a goal" })).toBeVisible();
  await expectGoodPage(page);
  await page.goto("/careers/chartered-accountant");
  await page.getByRole("button", { name: "Make this my goal" }).click();
  await page.getByRole("link", { name: "Open your roadmap" }).click();

  await expect(page.getByRole("heading", { level: 1, name: "Your roadmap", exact: true })).toBeVisible();
  await expect(page.getByText("0 of 5 steps done")).toBeVisible();
  await expectGoodPage(page);
  await step(page, "Register for the Foundation level").getByRole("button", { name: "Done" }).click();
  await expect(page.getByText("1 of 5 steps done")).toBeVisible();
  await expect(step(page, "Or start later with a degree")).toContainText("Your next step");
  await step(page, "Or start later with a degree").getByRole("button", { name: "Not for me" }).click();
  await expect(page.getByText("1 of 4 steps done")).toBeVisible();
  await expect(step(page, "Pass the Intermediate level")).toContainText("Your next step");
  await expectGoodPage(page);

  await openFromMenu(page, "Dashboard");
  await expect(page.getByRole("heading", { name: "Your next step" })).toBeVisible();
  await expect(page.getByText("Pass the Intermediate level").filter({ visible: true })).toBeVisible();
  await expectGoodPage(page);

  // Pressing "Done" again takes it back, and it stays that way after opening the page again.
  await openFromMenu(page, "Roadmap");
  await step(page, "Register for the Foundation level").getByRole("button", { name: "Done" }).click();
  await expect(page.getByText("0 of 4 steps done")).toBeVisible();
  await page.reload();
  await expect(page.getByText("0 of 4 steps done")).toBeVisible();
});

test("a step goes back if saving fails, and an unknown goal gets no invented steps", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/doctor/goal", { headers });
  await page.goto("/roadmap");
  await page.route("**/api/roadmap/**", (route) => route.abort());
  const done = step(page, "Qualify in NEET-UG").getByRole("button", { name: "Done" });
  await done.click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(done).toHaveAttribute("aria-pressed", "false");

  await page.request.put("/api/profile/goal", { headers, data: { goal: "Astronaut" } });
  await page.goto("/roadmap");
  await expect(page.getByText("we won’t guess them")).toBeVisible();
  await expectGoodPage(page);
});

test("the menu fits small phones", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  for (const width of [320, 360]) {
    await page.setViewportSize({ width, height: 640 });
    await page.goto("/roadmap");
    await page.getByRole("button", { name: "Menu" }).click();
    await expect(page.getByRole("link", { name: "Account" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  }
});
