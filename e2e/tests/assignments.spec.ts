import { expect, test } from "@playwright/test";
import { expectGoodPage, logInAsNewStudent } from "./helpers";

const ANSWER = "Subject: A charge of 590 rupees\n\nDear Sir or Madam,\n\nPlease tell me what this charge is for.";

test("a student writes, comes back, hands in, sees a sample and improves the text", async ({ page, request }) => {
  test.slow();
  await logInAsNewStudent(page, request);
  await page.goto("/practice");
  await page.getByRole("link", { name: "See the assignments" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Assignments" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: "A charge you don’t understand" }).click();

  const box = page.getByRole("textbox", { name: "Your answer" });
  await expect(page.getByRole("button", { name: "Hand in" })).toBeDisabled();
  await box.fill(ANSWER);
  await page.getByRole("checkbox", { name: /subject line/ }).check();
  await expect(page.getByText("Saved", { exact: true })).toBeVisible();
  await page.getByText("Hints", { exact: true }).click();
  await expectGoodPage(page);
  await page.reload();
  await expect(box).toHaveValue(ANSWER);
  await expect(page.getByRole("checkbox", { name: /subject line/ })).toBeChecked();

  // Words typed just before leaving are kept too, even when saving them on the way out fails.
  await page.route("**/draft", (route) => route.abort());
  await box.fill(`${ANSWER} Thanks.`);
  await page.reload();
  await expect(box).toHaveValue(`${ANSWER} Thanks.`);
  await page.unroute("**/draft");
  await box.fill(`${ANSWER} Thank you.`);
  await page.getByRole("link", { name: "All assignments" }).click();
  await expect(page.getByText("Started", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "A charge you don’t understand" }).click();
  await expect(box).toHaveValue(`${ANSWER} Thank you.`);

  await page.getByRole("button", { name: "Hand in" }).click();
  await expect(page.getByRole("heading", { name: "Your own check" })).toBeVisible();
  await expect(page.getByText("You ticked 1 of 5 points.", { exact: false })).toBeVisible();
  await expectGoodPage(page);

  // The AI is off for a new student, so nothing can be sent.
  await expect(page.getByRole("button", { name: /Show a sample|Get feedback/ })).toHaveCount(0);
  const writing = page.url();
  const { available, practice } = await (await page.request.get("/api/chats")).json();
  if (available && practice) {
    await page.request.post("/api/chats/turn-on", { headers: { origin: "http://localhost:3100" }, data: {} });
    await page.goto(writing);
    await page.getByRole("button", { name: "Show a sample" }).click();
    await expect(page.getByRole("heading", { name: "Your next step" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Show a sample" })).toHaveCount(0);
    await expect(page.getByText("This is a sample.")).toHaveCount(1);
    await expectGoodPage(page);
  }

  await page.getByRole("button", { name: "Write a better version" }).click();
  await expect(box).toHaveValue(`${ANSWER} Thank you.`);
  await expect(page.getByRole("checkbox", { name: /subject line/ })).not.toBeChecked();

  await page.getByRole("link", { name: "A charge you don’t understand" }).click();
  await expect(page.getByRole("link", { name: "Continue your new version" })).toBeVisible();
  await page.getByRole("button", { name: "Delete this version" }).click();
  await page.getByRole("button", { name: "Delete for good" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Assignments" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What you handed in" })).toHaveCount(0);
});
