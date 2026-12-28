import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const save = (page: Page, title: string) => page.getByRole("button", { name: `: ${title}` });

test("a student finds resources for the goal, saves one and finds it again", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/doctor/goal", { headers });
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Learn", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Learn" })).toBeVisible();
  await expect(page.getByText(/^\d+ resources for Doctor$/)).toBeVisible();
  await expect(page.getByRole("link", { name: /SATHEE preparation for NEET/ })).toHaveAttribute("href", /^https:\/\/sathee\.iitk\.ac\.in\//);
  await expect(page.getByRole("link", { name: /CS50/ })).toHaveCount(0);
  await expectGoodPage(page);

  await field(page, "Career").selectOption({ label: "Every career" });
  await field(page, "Type").selectOption({ label: "Courses" });
  await field(page, "Search the library").fill("harvard");
  await page.getByRole("button", { name: "Show", exact: true }).click();
  await expect(page.getByText("1 resource", { exact: true })).toBeVisible();
  const button = save(page, "CS50: Introduction to Computer Science");
  await expect(button).toHaveAttribute("aria-pressed", "false");
  const saved = page.waitForResponse("**/api/library/cs50/saved");
  await button.click();
  await expect(button).toHaveAttribute("aria-pressed", "true");
  expect((await saved).status()).toBe(204);

  await page.goto("/learn?career=&saved=yes");
  await expect(page.getByText("1 resource", { exact: true })).toBeVisible();
  await expectGoodPage(page);
  await save(page, "CS50: Introduction to Computer Science").click();
  await expect(page.getByText("Nothing you’ve saved matches these choices.")).toBeVisible();
  await page.getByRole("link", { name: "See the whole library" }).click();
  await expect(page.getByText("107 resources", { exact: true })).toBeVisible();
  await expectGoodPage(page);
});

test("roadmap steps show their resources, and a failed save goes back", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/electrician/goal", { headers });
  await page.goto("/roadmap");
  await expect(page.getByRole("link", { name: /NCERT textbooks/ })).toBeVisible();
  const book = page.getByRole("link", { name: /Books and practice for the Electrician course/ }).first();
  await expect(book).toBeHidden();
  await page.getByText(/^Free study resources \(1\)/).first().click();
  await expect(book).toBeVisible();
  await expectGoodPage(page);

  await page.goto("/learn");
  await page.route("**/api/library/**", (route) => route.abort());
  const button = save(page, "NCERT Exemplar problems");
  await button.click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(button).toHaveAttribute("aria-pressed", "false");
});
