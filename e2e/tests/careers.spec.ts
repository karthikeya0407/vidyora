import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

test("a student searches, reads a career with its sources and makes it their goal", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Careers", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Explore careers" })).toBeVisible();
  await expectGoodPage(page);

  await field(page, "Search careers").fill("wizard zzz");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText("We don’t have this career yet.")).toBeVisible();
  await expectGoodPage(page);
  await field(page, "Search careers").fill("mbbs");
  await field(page, "Search careers").press("Enter");
  await expect(page.getByText("1 career checked for India and 0 other jobs for “mbbs”")).toBeVisible();
  await page.getByRole("link", { name: "Doctor" }).click();

  await expect(page.getByRole("heading", { level: 1, name: "Doctor" })).toBeVisible();
  await expect(page.getByRole("link", { name: /National Medical Commission/ }).first()).toHaveAttribute("href", /^https:\/\/nmc\.org\.in\//);
  await expect(page.getByRole("heading", { name: "What we haven’t confirmed yet" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Make this my goal" }).click();
  await expect(page.getByText("This is your goal")).toBeVisible();

  await page.goto("/careers/nurse");
  await expect(page.getByText("Your goal now is Doctor.")).toBeVisible();
  await page.getByRole("button", { name: "Make this my goal" }).click();
  await expect(page.getByText("This is your goal")).toBeVisible();
  await page.goto("/profile");
  await expect(page.locator("dd", { hasText: "Nurse" })).toBeVisible();
  await expect(page.locator("dd", { hasText: "Doctor" })).toBeVisible();
});

test("other countries are told the rules are for India, and unknown careers are explained", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const headers = { origin: "http://localhost:3100" };
  await page.request.put("/api/profile/place", { headers, data: { country_code: "KE" } });
  await page.goto("/careers/electrician");
  await expect(page.getByText("We haven’t checked the rules for Kenya yet.")).toBeVisible();
  await page.goto("/careers/astronaut");
  await expect(page.getByRole("heading", { name: "We don’t have this page" })).toBeVisible();
  await expectGoodPage(page);
});

test("a student browses every job by field and education, and chooses one", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/careers");
  await expect(page.getByText(/^39 careers checked for India and 925 other jobs$/)).toBeVisible();
  await page.getByRole("link", { name: /^Health \d+ jobs$/ }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Health" })).toBeVisible();
  await expect(page.getByText("Page 1 of 2")).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: "Next", exact: true }).click();
  await expect(page.getByText("Page 2 of 2")).toBeVisible();

  await field(page, "Education it usually needs").selectOption({ label: "Vocational training or a short degree" });
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("link", { name: "Dental Hygienists" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Dental Hygienists" })).toBeVisible();
  await expect(page.getByText("Not checked for India yet.", { exact: true })).toBeVisible();
  await expect(page.getByText("USDOL/ETA has not approved").filter({ visible: true })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Make this my goal" }).click();
  await expect(page.getByText("This is your goal")).toBeVisible();
  await page.getByRole("link", { name: "Open your roadmap" }).click();
  await expect(page.getByRole("heading", { name: "No roadmap for Dental Hygienists yet" })).toBeVisible();
  await page.goto("/jobs/wizard");
  await expect(page.getByRole("heading", { name: "We don’t have this page" })).toBeVisible();
});

test("a misspelled search with strict choices still finds the job", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/careers?q=ai+enginner&field=Computers+and+mathematics&education=4");
  await expect(page.getByText("0 jobs found for “ai engineer”. You typed “ai enginner”.")).toBeVisible();
  await page.getByRole("link", { name: "Search every field and education" }).click();
  await expect(page.getByText("Also called AI Engineer")).toBeVisible();
  await expectGoodPage(page);
});

test("careers need a login", async ({ page }) => {
  await page.goto("/careers/doctor");
  await expect(page).toHaveURL(/\/login$/);
});
