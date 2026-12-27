import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, field, newEmail, openEmailedLink, PASSWORD } from "./helpers";

async function fillRegistration(page: Page, email: string, birthDate = "2000-01-15") {
  await page.goto("/register");
  await field(page, "Your name").fill("Asha");
  await field(page, "Email").fill(email);
  await field(page, "Date of birth").fill(birthDate);
  await field(page, "Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
}

test("logging in before confirming the email shows where the email is", async ({ page }) => {
  const email = newEmail();
  await fillRegistration(page, email);
  await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
  await page.goto("/login");
  await expect(page.getByRole("link", { name: /test mailbox/ })).toHaveCount(0);
  await field(page, "Email").fill(email);
  await field(page, "Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("Confirm your email first.")).toBeVisible();
  await expect(page.getByRole("link", { name: /test mailbox/ })).toHaveAttribute("href", "http://localhost:8025");
  await expectGoodPage(page);
});

test("a student registers, confirms, logs out, resets the password and logs in", async ({ page, request }) => {
  const email = newEmail();
  await fillRegistration(page, email);
  await expect(page.getByRole("heading", { name: "Check your email" })).toBeVisible();
  await expect(page.getByRole("link", { name: /test mailbox/ })).toHaveAttribute("href", "http://localhost:8025");

  await openEmailedLink(page, request, email, "Confirm your email");
  await field(page, "Password").fill("not my password");
  await page.getByRole("button", { name: "Confirm email" }).click();
  await expect(page.getByText("That password is not correct.")).toBeVisible();
  await field(page, "Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Confirm email" }).click();
  await expect(page.getByRole("heading", { name: "Welcome, Asha" })).toBeVisible();

  await page.getByRole("link", { name: "Account" }).click();
  await expect(page.getByText(email)).toBeVisible();
  await page.getByRole("button", { name: "Log out", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Log in" })).toBeVisible();
  // The Back button must not bring the private page back.
  await page.goBack();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByText(email)).toHaveCount(0);
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/login$/);

  await page.getByRole("link", { name: "I forgot my password" }).click();
  await expect(page.getByRole("heading", { name: "Choose a new password" })).toBeVisible();
  await field(page, "Email").fill(email);
  await page.getByRole("button", { name: "Send link" }).click();
  await expect(page.getByText(/If that address has an account/)).toBeVisible();
  await openEmailedLink(page, request, email, "Choose a new");
  await field(page, "New password").fill("orange window seventeen");
  await page.getByRole("button", { name: "Save password" }).click();
  await page.getByRole("link", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { name: "Log in" })).toBeVisible();

  await field(page, "Email").fill(email);
  await field(page, "Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByText("The email or password is not correct.")).toBeVisible();
  await field(page, "Password").fill("orange window seventeen");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("heading", { name: "Welcome, Asha" })).toBeVisible();
});

test("someone under 18 is told clearly and kindly", async ({ page }) => {
  await fillRegistration(page, newEmail(), `${new Date().getFullYear() - 15}-01-15`);
  await expect(page.getByText(/open only to people aged 18 or over/)).toBeVisible();
});

test("a broken link explains what to do", async ({ page }) => {
  await page.goto("/verify-email");
  await expect(page.getByRole("heading", { name: "This link no longer works" })).toBeVisible();
  await page.goto(`/reset-password#${"x".repeat(43)}`);
  await field(page, "New password").fill(PASSWORD);
  await page.getByRole("button", { name: "Save password" }).click();
  await expect(page.getByRole("link", { name: "Get a new link" })).toBeVisible();
});

test.describe("before the page's scripts have loaded", () => {
  test.use({ javaScriptEnabled: false });

  for (const path of ["/register", "/login", "/verify-email", "/forgot-password", "/reset-password"]) {
    test(`${path} cannot leak a password into the address`, async ({ page }) => {
      await page.goto(path);
      await expect(page.locator("form")).toHaveAttribute("method", "post");
      await expect(page.locator("button[type=submit]")).toBeDisabled();
    });
  }
});

for (const path of ["/", "/register", "/login", "/forgot-password"]) {
  test(`${path} is accessible and fits the screen`, async ({ page }) => {
    await page.goto(path);
    await expectGoodPage(page);
  });
}
