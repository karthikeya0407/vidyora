import { expect, test } from "@playwright/test";
import { expectGoodPage, logInAsNewStudent } from "./helpers";

test("an address that does not exist leads back home", async ({ page }) => {
  expect((await page.goto("/no-such-page"))?.status()).toBe(404);
  await expect(page.getByRole("heading", { level: 1, name: "We don’t have this page" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: "Go to the home page" }).click();
  await expect(page).toHaveURL("/");
});

test("browser tabs say what is open", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  for (const [address, title] of [
    ["/careers/doctor", "Doctor"],
    ["/practice/assignments/essay-digital-payments", "Digital payments in small towns"],
    ["/careers/no-such-career", "VIDYORA"],
  ]) {
    await page.goto(address);
    await expect(page).toHaveTitle(new RegExp(title));
  }
  await expect(page.getByRole("heading", { level: 1, name: "We don’t have this page" })).toBeVisible();
});

test("on a phone the menu stays closed until it is needed", async ({ page, request, isMobile }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/plan");
  const menu = page.getByRole("button", { name: "Menu" });
  const resume = page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Resume" });
  if (!isMobile) {
    await expect(menu).toBeHidden();
    await expect(resume).toBeVisible();
    return;
  }
  await expect(resume).toBeHidden();
  await menu.click();
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  await expectGoodPage(page);
  await resume.click();
  await expect(page.getByRole("heading", { level: 1, name: "Resume" })).toBeVisible();
  await expect(resume).toBeHidden();
});
