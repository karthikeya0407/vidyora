import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { expectGoodPage, field, logInAsNewStudent, PASSWORD } from "./helpers";

test("a student corrects their name, downloads their data and deletes the account", async ({ page, request }) => {
  const email = await logInAsNewStudent(page, request);
  await page.goto("/account");
  await expectGoodPage(page);

  await field(page, "Your name").fill("Asha Rao");
  await page.getByRole("button", { name: "Save name" }).click();
  await expect(page.getByText("Name saved")).toBeVisible();
  await page.getByRole("link", { name: "Dashboard", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Welcome, Asha Rao" })).toBeVisible();
  await page.getByRole("link", { name: "Account" }).click();

  const downloading = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download my data" }).click();
  const download = await downloading;
  expect(download.suggestedFilename()).toBe("vidyora-my-data.json");
  const data = JSON.parse(await readFile(await download.path(), "utf8"));
  expect(data.account).toMatchObject({ name: "Asha Rao", email });

  await page.getByRole("button", { name: "Delete my account" }).click();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Keep my account" }).click();
  await page.getByRole("button", { name: "Delete my account" }).click();
  await field(page, "Password").fill("not my password");
  await page.getByRole("button", { name: "Delete everything" }).click();
  await expect(page.getByText("That password is not correct.")).toBeVisible();
  await field(page, "Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Delete everything" }).click();
  await expect(page.getByRole("heading", { name: "Your account is deleted" })).toBeVisible();
  await page.goto("/profile");
  await expect(page).toHaveURL(/\/login$/);
});
