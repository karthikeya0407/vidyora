import { expect, test } from "@playwright/test";
import { choosePdf, expectGoodPage, field, logInAsNewStudent, makePdf } from "./helpers";

test("a student asks about chosen pages of their PDF, after agreeing to send them", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const { practice } = await (await page.request.get("/api/chats")).json();
  test.skip(!practice, "A real AI is connected. These tests must never spend money.");

  await page.goto("/learn/pdfs");
  const lines = ["The cell", "The nucleus", "The membrane", "Energy", "Plants", "Animals", "Review"];
  await choosePdf(page, "Biology notes.pdf", makePdf(lines));
  await page.getByRole("button", { name: "Next page" }).click();
  await page.getByRole("link", { name: "Ask about this page" }).click();
  // Turning on the AI keeps the page that was chosen.
  await page.getByRole("button", { name: "I agree, turn on the AI" }).click();

  const chooser = page.getByRole("region", { name: "Pages from Biology notes" });
  const pictures = chooser.getByRole("img");
  const from = chooser.getByLabel("From page");
  const to = chooser.getByLabel("to page");
  await expect(from).toHaveValue("2");
  await expect(pictures).toHaveCount(1);
  await field(page, "Your message").fill("What is this about?");
  const send = page.getByRole("button", { name: "Send", exact: true });
  await expect(send).toBeDisabled();
  await expectGoodPage(page);
  await chooser.getByRole("button", { name: "I agree, use my pages" }).click();
  await expect(send).toBeEnabled();

  // Never more than five pages, and never a page that does not exist.
  await to.fill("99");
  await to.press("Enter");
  await expect(to).toHaveValue("7");
  await expect(from).toHaveValue("3");
  await expect(pictures).toHaveCount(5);
  await from.fill("2");
  await from.press("Tab");
  await to.fill("3");
  await to.press("Tab");
  await expect(pictures).toHaveCount(2);
  await expect(send).toBeEnabled();
  await expectGoodPage(page);

  const sent = page.waitForRequest("**/api/chats/messages");
  await send.click();
  const { pdf } = (await sent).postDataJSON();
  expect(pdf.pages.map((one: { page: number }) => one.page)).toEqual([2, 3]);
  expect(JSON.stringify(pdf)).not.toContain("Biology");
  await expect(page).toHaveURL(/chat\?id=/);
  await expect(page.getByText("With pages 2, 3 of Biology notes")).toBeVisible();
  await expect(chooser).toHaveCount(0);
  await expectGoodPage(page);

  // The next PDF needs no second agreement, and can be taken away again.
  await page.getByRole("link", { name: "Biology notes" }).click();
  await page.getByRole("link", { name: "Ask about this page" }).click();
  await expect(pictures).toHaveCount(1);
  await expect(chooser.getByRole("button")).toHaveCount(0);
  await chooser.getByRole("link", { name: "Remove" }).click();
  await expect(chooser).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Teach me quadratic equations" })).toBeEnabled();
});
