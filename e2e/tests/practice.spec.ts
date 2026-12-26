import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
const question = (page: Page, number: number) => page.getByRole("group").nth(number - 1);

test("a student takes a timed test, leaves, comes back and learns from the results", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Practice", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Practice" })).toBeVisible();
  await expectGoodPage(page);
  await button(page, "Maths: Start, 10 minutes").click();
  await expect(page.getByRole("heading", { level: 1, name: "Maths test" })).toBeVisible();
  await expect(page.getByRole("timer")).toHaveText(/^(10:00|9:\d\d)$/);
  await expectGoodPage(page);

  const saved = page.waitForResponse("**/answer");
  await question(page, 1).getByRole("radio").nth(1).check();
  expect((await saved).status()).toBe(204);
  await expect(page.getByText("1 of 10 answered")).toBeVisible();

  await page.goto("/practice");
  await expect(page.getByRole("heading", { name: "Your test is still open: Maths" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Start/ })).toHaveCount(0);
  await expectGoodPage(page);
  await page.getByRole("link", { name: "Continue the test" }).click();
  await expect(question(page, 1).getByRole("radio").nth(1)).toBeChecked();

  await button(page, "Finish").click();
  await expect(page.getByText("9 questions have no answer.")).toBeVisible();
  await expectGoodPage(page);
  await button(page, "Finish anyway").click();
  await expect(page.getByRole("heading", { level: 1, name: "Maths results" })).toBeVisible();
  await expect(page.getByText(/^[01] of 10 right$/)).toBeVisible();
  await expect(page.getByText("Correct answer")).toHaveCount(10);
  await expectGoodPage(page);

  await page.getByRole("link", { name: "Take another test" }).click();
  await expect(page.getByRole("heading", { name: "Your last tests" })).toHaveCount(1);
  await expect(page.getByRole("link", { name: /^Maths on/ })).toBeVisible();
  await expectGoodPage(page);
});

test("a test can be taken without a clock, and other people's tests stay hidden", async ({ page, request, browser }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/practice");
  await button(page, "English: No clock").click();
  await expect(page.getByRole("heading", { level: 1, name: "English test" })).toBeVisible();
  await expect(page.getByRole("timer")).toHaveCount(0);
  const address = page.url();

  const other = await browser.newPage();
  await other.goto(address);
  await expect(other).toHaveURL(/\/login$/);
  await logInAsNewStudent(other, request);
  await other.goto(address);
  await expect(other.getByRole("heading", { name: "We don’t have this page" })).toBeVisible();
  await other.close();
});

test("general awareness results show where each fact was checked", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const made = await page.request.post("/api/practice/tests", { headers, data: { subject: "awareness" } });
  const id = (await made.json()).id;
  await page.request.post(`/api/practice/tests/${id}/finish`, { headers });
  await page.goto(`/practice/${id}`);
  await expect(page.getByRole("heading", { level: 1, name: "General awareness results" })).toBeVisible();
  await expect(page.getByText(/^Source:/)).toHaveCount(10);
  await expectGoodPage(page);
});

test("an answer is taken back if saving fails", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const made = await page.request.post("/api/practice/tests", { headers, data: { subject: "reasoning" } });
  await page.goto(`/practice/${(await made.json()).id}`);
  await page.route("**/answer", (route) => route.abort());
  const choice = question(page, 2).getByRole("radio").first();
  await choice.click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(choice).not.toBeChecked();
  await expect(page.getByText("0 of 10 answered")).toBeVisible();
});

test("a full-length exam goes part by part and takes marks off for wrong answers", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/practice");
  await page.getByRole("link", { name: "Bank officer, first exam" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Bank officer, first exam" })).toBeVisible();
  await expect(page.getByRole("link", { name: /IBPS officer notice, 2026/ })).toBeVisible();
  await expectGoodPage(page);
  await button(page, "Bank officer, first exam: Start, 60 minutes").click();

  const part = (name: string) => page.getByRole("heading", { level: 2, name });
  await expect(part("Part 1 of 3: English")).toBeVisible();
  await expect(page.getByRole("timer")).toHaveText(/^(20:00|19:\d\d)$/);
  await expect(page.getByText("0 of 30 answered")).toBeVisible();
  await expectGoodPage(page);
  const saved = page.waitForResponse("**/answer");
  await question(page, 1).getByRole("radio").first().check();
  await saved;
  await button(page, "Next part").click();
  await expect(page.getByText(/^29 questions have no answer. You can’t come back to this part.$/)).toBeVisible();
  await button(page, "Next part anyway").click();

  await expect(part("Part 2 of 3: Maths")).toBeFocused();
  await expect(page.getByText("0 of 35 answered")).toBeVisible();
  await page.reload();
  await expect(part("Part 2 of 3: Maths")).toBeVisible();
  await button(page, "Next part").click();
  await button(page, "Next part anyway").click();
  await expect(part("Part 3 of 3: Reasoning")).toBeVisible();
  await button(page, "Finish").click();
  await button(page, "Finish anyway").click();

  // One answer in English is worth 1 mark if it is right and takes 0.25 if it is wrong.
  await expect(page.getByText(/^(1|-0.25) of 100 marks$/)).toBeVisible();
  await expect(page.getByRole("row", { name: /^Maths 0 0 35 0 of 30$/ })).toBeVisible();
  await expectGoodPage(page);
  await page.getByText("Reasoning: answers and explanations").click();
  await expect(page.getByText("Correct answer").filter({ visible: true })).toHaveCount(35);
  await page.goto("/practice");
  await expect(page.getByText(/of 100 marks$/)).toBeVisible();
  await expect(page.getByText("(study this again)").filter({ visible: true }).first()).toBeVisible();
  await expectGoodPage(page);
});
