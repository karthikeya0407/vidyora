import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const send = (page: Page) => page.getByRole("button", { name: "Send", exact: true });
// On a phone the chats are behind a button.
const openList = async (page: Page) => {
  const button = page.getByRole("button", { name: "Chats", exact: true });
  if (await button.isVisible()) await button.click();
};
const messages = (page: Page) => page.getByRole("list", { name: "Messages" }).filter({ visible: true });

test.beforeEach(async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const { practice } = await (await page.request.get("/api/chats")).json();
  test.skip(!practice, "A real AI is connected. These tests must never spend money.");
});

test("a student turns on the AI, chats, returns to a chat and turns it off", async ({ page }) => {
  await page.request.post("/api/careers/doctor/goal", { headers });
  await page.goto("/roadmap");
  await page.getByRole("link", { name: /Explain this step.*Qualify in NEET-UG/ }).click();
  await expect(page.getByRole("heading", { name: "Before you start" })).toBeVisible();
  await expect(page.getByText("Practice mode.")).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "I agree, turn on the AI" }).click();

  await expect(page.getByRole("heading", { name: "New chat" })).toBeVisible();
  await expect(page.getByText("20 of 20 messages left today")).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Teach me quadratic equations" }).click();
  // The answer appears while it is being written.
  await expect(page.getByRole("button", { name: "Writing" })).toBeVisible();
  await expect(messages(page).getByText("This is a practice answer.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Writing" })).toBeVisible();
  await expect(messages(page).locator("pre")).toContainText("Hello, VIDYORA");
  await expect(messages(page).locator(".katex").first()).toBeVisible();
  await expect(page).toHaveURL(/chat\?id=/);
  await expect(page.getByText("19 of 20 messages left today")).toBeVisible();
  await expect(messages(page).getByRole("listitem").filter({ has: page.getByRole("heading", { level: 2 }) })).toHaveCount(1);
  await expectGoodPage(page);

  await field(page, "Your message").fill("And an example?");
  await send(page).click();
  await expect(page.getByText("18 of 20 messages left today")).toBeVisible();
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);

  await page.reload();
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);
  await openList(page);
  await page.getByRole("link", { name: "New chat" }).filter({ visible: true }).click();
  await expect(page.getByRole("heading", { name: "New chat" })).toBeVisible();
  await openList(page);
  await expectGoodPage(page);
  await page.getByRole("link", { name: /^Teach me quadratic/ }).filter({ visible: true }).click();
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);

  // The message box stays on screen however long the chat is.
  await expect(field(page, "Your message")).toBeInViewport();
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByText("What the AI is told about you").click();
  await expect(page.getByRole("definition").filter({ hasText: "Doctor" })).toBeVisible();
  await page.getByRole("button", { name: "Delete this chat" }).click();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByRole("heading", { name: "New chat" })).toBeVisible();
  await expect(page.getByRole("link", { name: /^Teach me quadratic/ })).toHaveCount(0);

  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByRole("button", { name: "Turn off the AI" }).click();
  await page.getByRole("button", { name: "Turn off and delete" }).click();
  await expect(page.getByRole("heading", { name: "Before you start" })).toBeVisible();
});

test("a failed message is not lost, and leaving does not lose an answer", async ({ page }) => {
  await page.request.post("/api/chats/turn-on", { headers });
  await page.goto("/chat");
  await page.route("**/api/chats/messages", (route) => route.abort());
  await page.getByRole("button", { name: "Make a weekly plan" }).click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(field(page, "Your message")).toHaveValue(/weekly plan/);
  await expectGoodPage(page);

  await page.unroute("**/api/chats/messages");
  await send(page).click();
  await expect(messages(page).getByText("This is a practice answer.")).toBeVisible();
  await page.goto("/dashboard");
  await expect(async () => {
    const { chats } = await (await page.request.get("/api/chats")).json();
    expect(chats).toHaveLength(1);
  }).toPass({ timeout: 10_000 });
});

test("a computer sends with Enter and a phone starts a new line", async ({ page, isMobile }) => {
  await page.request.post("/api/chats/turn-on", { headers });
  await page.goto("/chat");
  await field(page, "Your message").fill("Hello");
  await page.keyboard.press("Enter");
  if (isMobile) await expect(field(page, "Your message")).toHaveValue("Hello\n");
  else await expect(messages(page).getByText("This is a practice answer.")).toBeVisible();
});

test("the round icon opens a small chat that stays open from page to page", async ({ page }) => {
  const box = page.getByRole("dialog", { name: "AI chat" });
  await page.goto("/careers");
  await page.getByRole("button", { name: "Open the AI chat" }).click();
  await expect(box.getByRole("link", { name: "Turn on the AI" })).toBeVisible();
  await expectGoodPage(page);
  await page.request.post("/api/chats/turn-on", { headers });

  await page.goto("/careers");
  await page.getByRole("button", { name: "Open the AI chat" }).click();
  await box.getByRole("button", { name: "Make a weekly plan" }).click();
  await expect(box.getByText("This is a practice answer.")).toBeVisible();
  await expect(box.getByText("19 of 20 messages left today")).toBeVisible();
  await expect(page).toHaveURL(/careers$/);
  await field(page, "Your message").fill("And on Sunday?");
  await box.getByRole("button", { name: "Send", exact: true }).click();
  await expect(box.getByText("18 of 20 messages left today")).toBeVisible();
  await expect(box.getByRole("heading", { level: 2 })).toHaveCount(2);
  await expectGoodPage(page);

  await page.keyboard.press("Escape");
  await expect(box).toBeHidden();
  await page.getByRole("link", { name: "Learn", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Learn" })).toBeVisible();
  await page.getByRole("button", { name: "Open the AI chat" }).click();
  await expect(box.getByRole("heading", { level: 2 })).toHaveCount(2);
  await box.getByRole("link", { name: "Full screen" }).click();
  await expect(page).toHaveURL(/chat\?id=/);
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);

  await page.goto("/chat?id=01a2b17d-0000-7000-8000-000000000000");
  await expect(page.getByRole("heading", { name: "We don’t have this chat" })).toBeVisible();
});
