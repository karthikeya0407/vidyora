import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const button = (page: Page, name: string | RegExp) => page.getByRole("button", { name, exact: true });
const title = (page: Page, name: string) => expect(page.getByRole("heading", { level: 1, name })).toBeVisible();
const next = (page: Page) => button(page, "Save and continue").click();

test("a student answers every question, sees the profile and changes the goal", async ({ page, request, isMobile }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Tell us about you" }).click();

  await title(page, "Where do you live?");
  await expectGoodPage(page);
  await field(page, "Country").selectOption({ label: "India" });
  await field(page, "State or union territory").fill("Telangana");
  await field(page, "Town or city").fill("Warangal");
  await next(page);

  await title(page, "What are you studying?");
  await button(page, "Class 11 or 12 (Intermediate)").click();
  await field(page, "Which class or grade are you in?").fill("Class 12");
  await field(page, "Your stream or main field").fill("Commerce");
  await field(page, "Your subjects").fill("Accounts, Economics");
  await field(page, "Your subjects").press("Enter");
  await expect(button(page, "Remove Economics")).toBeVisible();
  await field(page, "Your subjects").fill("Maths"); // typed but never added: must still be saved
  await expectGoodPage(page);
  await next(page);

  await title(page, "What do you want to become?");
  await field(page, "I want to become").fill("वित्तीय विश्लेषक");
  await button(page, "I’m new to it").click();
  await field(page, "Your interests").fill("cricket");
  await button(page, "Add to your interests").click();
  await expectGoodPage(page);
  await next(page);

  await title(page, "What can you already do?");
  await field(page, "Your skills").fill("Excel");
  await button(page, "Add to your skills").click();
  await field(page, "How good are you at Excel?").selectOption("confident");
  await expectGoodPage(page);
  await next(page);

  await title(page, "How do you like to learn?");
  await field(page, "Language you learn best in").fill("Hindi");
  await button(page, "Watching videos").click();
  await button(page, "Only free resources").click();
  await expectGoodPage(page);
  await next(page);

  await title(page, "When can you study?");
  await button(page, "Monday").click();
  await button(page, "Saturday").click();
  await button(page, "1 hour").click();
  await expectGoodPage(page);
  await next(page);

  await title(page, "Welcome, Asha");
  await expect(page.getByText("वित्तीय विश्लेषक").filter({ visible: true })).toBeVisible();
  await expectGoodPage(page);

  await page.getByRole("link", { name: isMobile ? /^Signed in as/ : "Profile", exact: !isMobile }).click();
  await title(page, "Your profile");
  for (const answer of [
    "India", "Warangal", "Class 12", "Accounts, Economics, Maths", "cricket", "Excel (confident)", "Hindi",
    "Only free resources", "Monday, Saturday", "1 hour",
  ]) {
    await expect(page.getByRole("definition").filter({ hasText: answer }).first()).toBeVisible();
  }
  await expectGoodPage(page);

  await page.getByRole("link", { name: "Change your goal" }).click();
  await title(page, "What do you want to become?");
  await field(page, "I want to become").fill("Lawyer");
  await button(page, "Save changes").click();
  await title(page, "Your profile");
  await expect(page.getByRole("definition").filter({ hasText: "Lawyer" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("definition").filter({ hasText: "Lawyer" })).toBeVisible();
});

test("a student can skip, leave, come back, and say they are not sure", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/onboarding/place");
  await button(page, "Skip").click();
  await title(page, "What are you studying?");
  await button(page, "Skip").click();
  await title(page, "What do you want to become?");

  await page.goto("/dashboard");
  await expect(page.getByText("4 of 6 questions left")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Study tip for today" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: "Continue" }).click();
  await page.getByLabel("I’m not sure yet").check();
  await expect(field(page, "I want to become")).toHaveCount(0);
  await next(page);

  // Back must leave a page that still works.
  await title(page, "What can you already do?");
  await page.goBack();
  await title(page, "What do you want to become?");
  await next(page);
  await title(page, "What can you already do?");

  for (const heading of ["How do you like to learn?", "When can you study?", "Welcome, Asha"]) {
    await button(page, "Skip").click();
    await title(page, heading);
  }
  await expect(page.getByText("Still exploring")).toBeVisible();
});

test("private pages send visitors to the login page", async ({ page }) => {
  for (const path of ["/profile", "/onboarding/goal", "/dashboard"]) {
    await page.goto(path);
    await expect(page).toHaveURL(/\/login$/);
  }
});
