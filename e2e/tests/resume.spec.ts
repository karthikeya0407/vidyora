import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };

test("a student writes a resume, saves it as a PDF and deletes it", async ({ page, request }) => {
  const email = await logInAsNewStudent(page, request);
  await page.request.put("/api/profile/studies", {
    headers,
    data: { education_level: "undergraduate", education_detail: "BCom, second year" },
  });
  await page.goto("/skills");
  await page.getByRole("link", { name: "Make your resume" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Resume" })).toBeVisible();

  // It starts with what the student already told us.
  const sheet = page.getByRole("article");
  await expect(sheet.getByRole("heading", { name: "Asha" })).toBeVisible();
  await expect(sheet.getByText(email)).toBeVisible();
  await expect(sheet.getByRole("heading", { name: "BCom, second year" })).toBeVisible();
  await expect(sheet.getByRole("heading", { name: "Projects" })).toHaveCount(0);
  await expectGoodPage(page);

  await field(page, "Full name").fill("Asha Rao");
  await field(page, "Skills").fill("Excel,, Tally");
  await page.getByRole("button", { name: "Add a project" }).click();
  const first = page.getByRole("group", { name: "Projects 1" });
  await first.getByLabel("Project name").fill("Shop accounts");
  await first.getByLabel("What it does and what your part was").fill("- Made the sheet\n- Taught my uncle to use it");
  await page.getByRole("button", { name: "Add another project" }).click();
  await page.getByRole("group", { name: "Projects 2" }).getByLabel("Project name").fill("Book club");
  await page.getByRole("button", { name: "Move up project 2" }).click();
  await expect(sheet.getByRole("heading", { level: 5 })).toHaveText(["BCom, second year", "Book club", "Shop accounts"]);
  await page.getByRole("button", { name: "Remove project 1" }).click();
  await expect(sheet.getByText("Book club")).toHaveCount(0);
  await expect(page.getByRole("status").filter({ hasText: /^Saved$/ })).toBeVisible();

  // Words typed just before leaving are kept too.
  await field(page, "Phone").fill("90000 00000");
  await page.reload();
  await expect(sheet.getByText("90000 00000")).toBeVisible();
  await expect(sheet.getByText("Excel, Tally")).toBeVisible();
  await expect(sheet.getByRole("listitem").filter({ hasText: /^Made the sheet$/ })).toBeVisible();
  await expectGoodPage(page);

  // The print window itself belongs to the browser, so look at what it receives.
  await page.evaluate(() => {
    window.print = () => {
      document.body.dataset.printed = document.title;
      window.dispatchEvent(new Event("afterprint"));
    };
  });
  await page.getByRole("button", { name: "Save as PDF" }).click();
  await expect(page.locator("body")).toHaveAttribute("data-printed", "Asha Rao resume");
  await expect(page).toHaveTitle("Resume | VIDYORA");
  await page.emulateMedia({ media: "print" });
  await expect(sheet).toBeVisible();
  for (const hidden of [
    page.getByRole("heading", { level: 1 }),
    page.getByRole("button", { name: "Save as PDF" }),
    page.getByRole("navigation", { name: "Main" }),
    page.getByLabel("Full name"),
  ]) {
    await expect(hidden).toBeHidden();
  }
  const pdf = (await page.pdf({ preferCSSPageSize: true })).toString("latin1");
  expect(pdf.match(/\/Type\s*\/Page\b(?!s)/g)).toHaveLength(1);
  await page.emulateMedia({ media: null });

  await page.getByRole("button", { name: "Delete and start again" }).click();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Yes, delete it" }).click();
  await expect(sheet.getByText("90000 00000")).toHaveCount(0);
  await expect(sheet.getByRole("heading", { name: "BCom, second year" })).toBeVisible();
  expect((await (await page.request.get("/api/resume")).json()).saved).toBe(false);
});
