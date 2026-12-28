import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const PLANE = "/api/projects/paper-plane-test/work";
const TITLE = "A fair test with paper planes";

test("a student follows a project, finishes it and adds it to the resume", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/pilot/goal", { headers });

  // Open the resume first, so that an older copy of it is waiting in the browser.
  await page.goto("/resume");
  await field(page, "Phone").fill("90000 00000");
  await expect(page.getByRole("status").filter({ hasText: /^Saved$/ })).toBeVisible();
  await page.getByRole("link", { name: "Find a project to make" }).click();

  const forGoal = page.getByRole("region", { name: "For your goal: Pilot" });
  await expect(forGoal.getByRole("listitem")).toHaveCount(2);
  await expectGoodPage(page);
  await forGoal.getByRole("link", { name: TITLE }).click();
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Be careful" })).toBeVisible();
  const finish = page.getByRole("button", { name: "I finished it" });
  await expect(finish).toBeDisabled();
  await expectGoodPage(page);

  await page.getByRole("checkbox", { name: /Make one plane/ }).check();
  await page.getByRole("checkbox", { name: /Choose one change/ }).check();
  await expect(page.getByText("2 of 5 done")).toBeVisible();
  const made = field(page, "Tell it in two or three lines");
  await made.fill("Threw 15 times");
  // Words typed just before a refresh are kept.
  await page.reload();
  await expect(made).toHaveValue("Threw 15 times");
  await expect(page.getByText("2 of 5 done")).toBeVisible();

  await made.fill("Threw 15 times\nA clip on the nose added 2 metres");
  await finish.click();
  await expect(page.getByText(/^Finished on .+ You marked this yourself/)).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Add to my resume" }).click();
  await page.getByRole("link", { name: "Open your resume" }).click();

  const sheet = page.getByRole("article").filter({ visible: true });
  await expect(sheet.getByRole("heading", { name: TITLE })).toBeVisible();
  await expect(sheet.getByText("A clip on the nose added 2 metres")).toBeVisible();
  // Typing here must not bring back the older copy.
  await field(page, "Full name").fill("Asha Rao");
  await expect(page.getByRole("status").filter({ hasText: /^Saved$/, visible: true })).toBeVisible();

  // The Skill Passport lists it, without a level.
  await page.goto("/skills");
  const passport = page.getByRole("region", { name: "Projects you finished" });
  await expect(passport.getByText("VIDYORA has not checked them")).toBeVisible();
  await expect(passport.getByRole("link", { name: TITLE })).toBeVisible();
  await expect(page.getByText("No level yet")).toHaveCount(4);
  await expectGoodPage(page);

  const { resume } = await (await page.request.get("/api/resume")).json();
  expect([resume.name, resume.phone, resume.projects.length]).toEqual(["Asha Rao", "90000 00000", 1]);

  await page.goto("/practice");
  await page.getByRole("link", { name: "See the projects" }).click();
  await page.getByRole("region", { name: "You finished" }).getByRole("link", { name: TITLE }).click();
  await page.getByRole("button", { name: "Not finished yet" }).click();
  await expect(finish).toBeEnabled();
  await page.getByRole("button", { name: "Remove my work" }).click();
  await page.getByRole("button", { name: "Yes, remove it" }).click();
  await expect(page.getByText("0 of 5 done")).toBeVisible();
  await expect(made).toHaveValue("");
  expect((await (await page.request.get("/api/projects/paper-plane-test")).json()).work).toBeNull();
});

test("a started project is in the daily plan with its next step", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/pilot/goal", { headers });
  const { project } = await (await page.request.get("/api/projects/paper-plane-test")).json();
  await page.request.put(PLANE, { headers, data: { steps: [project.steps[0].key] } });
  const everyDay = { study_days: [1, 2, 3, 4, 5, 6, 7], daily_minutes: 60, study_time: null };
  await page.request.put("/api/profile/time", { headers, data: everyDay });
  await page.goto("/plan");
  await expect(page.getByText(`Next step: ${project.steps[1].title}.`)).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: `Your project: ${TITLE}` }).click();
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  await page.request.put(PLANE, { headers, data: { result: "Threw 15 times", finished: true } });
  await page.goto("/skills");
  await expect(page.getByRole("link", { name: TITLE })).toBeVisible();
});
