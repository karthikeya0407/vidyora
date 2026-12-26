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
// Every finished answer has one.
const copies = (page: Page) => messages(page).getByRole("button", { name: "Copy", exact: true });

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

  await expect(page.getByRole("heading", { name: "What do you want to learn?" })).toBeVisible();
  await expect(page.getByText(/messages left/)).toHaveCount(0);
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Teach me quadratic equations" }).click();
  // The answer appears while it is being written.
  await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
  await expect(messages(page).getByText("This is a practice answer.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
  await expect(messages(page).locator("pre")).toContainText("Hello, VIDYORA");
  await expect(messages(page).locator(".katex").first()).toBeVisible();
  // The second copy of a formula is only for screen readers.
  await expect(messages(page).locator(".katex-mathml").first()).toHaveCSS("position", "absolute");
  await expect(page).toHaveURL(/chat\?id=/);
  await expect(copies(page)).toHaveCount(1);
  await expect(
    messages(page)
      .getByRole("listitem")
      .filter({ has: page.getByRole("heading", { level: 2 }) }),
  ).toHaveCount(1);
  await expectGoodPage(page);

  await field(page, "Your message").fill("And an example?");
  await send(page).click();
  await expect(copies(page)).toHaveCount(2);
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);

  await page.reload();
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);
  await openList(page);
  await page.getByRole("link", { name: "New chat" }).filter({ visible: true }).click();
  await expect(page.getByRole("heading", { name: "What do you want to learn?" })).toBeVisible();
  await openList(page);
  await expectGoodPage(page);
  await page
    .getByRole("link", { name: /^Teach me quadratic/ })
    .filter({ visible: true })
    .click();
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(2);

  // The message box stays on screen however long the chat is.
  await expect(field(page, "Your message")).toBeInViewport();
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByText("What the AI is told about you").click();
  await expect(page.getByRole("definition").filter({ hasText: "Doctor" })).toBeVisible();
  await page.getByRole("button", { name: "Delete this chat" }).click();
  await expectGoodPage(page);
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByRole("heading", { name: "What do you want to learn?" })).toBeVisible();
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

test("one menu link opens the chat, and the chat list can be searched and folded away", async ({ page, isMobile }) => {
  await page.request.post("/api/chats/turn-on", { headers });
  await page.goto("/careers");
  await expect(page.getByRole("button", { name: /AI chat/ })).toHaveCount(0);
  await page.getByRole("link", { name: "Chat", exact: true }).filter({ visible: true }).click();
  await expect(page.getByRole("heading", { name: "What do you want to learn?" })).toBeVisible();
  await page.getByRole("button", { name: "Make a weekly plan" }).click();
  await expect(copies(page)).toHaveCount(1);
  await expect(messages(page).getByRole("button", { name: "Copy", exact: true })).toBeVisible();

  await openList(page);
  const search = page.getByRole("searchbox", { name: "Find a chat" }).filter({ visible: true });
  const chat = page.getByRole("link", { name: /^Make a weekly plan/ }).filter({ visible: true });
  await search.fill("nothing like this");
  await expect(page.getByText("No chat has this name.").filter({ visible: true })).toBeVisible();
  await expect(chat).toHaveCount(0);
  await search.fill("WEEKLY");
  await expect(chat).toBeVisible();
  await expect(page.getByRole("link", { name: "Dashboard", exact: true }).filter({ visible: true })).toBeVisible();
  await expectGoodPage(page);

  if (!isMobile) {
    await page.getByRole("button", { name: "Chat list" }).click();
    await expect(chat).toHaveCount(0);
    await expectGoodPage(page);
    await page.getByRole("link", { name: "New chat" }).click();
    await expect(page.getByRole("heading", { name: "What do you want to learn?" })).toBeVisible();
  }

  await page.goto("/chat?id=01a2b17d-0000-7000-8000-000000000000");
  await expect(page.getByRole("heading", { name: "We don’t have this chat" })).toBeVisible();
  await expectGoodPage(page);
});

test("an answer can be copied", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.request.post("/api/chats/turn-on", { headers });
  await page.goto("/chat");
  await page.getByRole("button", { name: "Make a weekly plan" }).click();
  await messages(page).getByRole("button", { name: "Copy", exact: true }).click();
  await expect(messages(page).getByRole("button", { name: "Copied" })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain("This is a practice answer.");
});

test("a student chooses how it explains, what it remembers and whether it sees results", async ({ page }) => {
  await page.request.post("/api/chats/turn-on", { headers });
  const { id } = await (
    await page.request.post("/api/practice/tests", { headers, data: { subject: "maths", timed: false } })
  ).json();
  await page.request.post(`/api/practice/tests/${id}/finish`, { headers });
  await page.goto("/chat");
  const way = page.getByLabel("Explain it", { exact: true });
  await way.selectOption("Step by step");
  await field(page, "Your message").fill("What is a cell?");
  const sent = page.waitForRequest("**/api/chats/messages");
  await send(page).click();
  expect((await sent).postDataJSON().way).toBe("steps");
  await expect(copies(page)).toHaveCount(1);
  await page.goto("/chat");
  await expect(way).toHaveValue("steps");

  await page.getByRole("button", { name: "Settings" }).click();
  const share = page.getByRole("checkbox", { name: "Let the chat use my practice results" });
  await expect(share).not.toBeChecked();
  await page.getByText("What the AI is told about you").click();
  await expect(page.getByRole("definition").filter({ hasText: "0 of 10 right" })).toHaveCount(0);
  await share.click();
  await expect(page.getByRole("definition").filter({ hasText: "Maths: 0 of 10 right" })).toBeVisible();
  await expect(share).toBeChecked();

  await page.getByLabel(/^For example/).fill("Explain maths with cricket");
  await page.getByRole("button", { name: "Remember", exact: true }).click();
  const note = page.getByRole("listitem").filter({ hasText: "Explain maths with cricket" });
  await expect(note).toBeVisible();
  await expect(page.getByRole("definition").filter({ hasText: "cricket" })).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("button", { name: /^Remove.*cricket/ }).click();
  await expect(note).toHaveCount(0);
});

test("a tap before the page is ready never shows a choice that was not saved", async ({ page }) => {
  await page.request.post("/api/chats/turn-on", { headers });
  // The page cannot react until its scripts arrive, so hold them back until we have looked.
  let sendScripts = () => {};
  const looked = new Promise<void>((done) => (sendScripts = done));
  await page.route(/_next\/.*\.js/, async (route) => {
    await looked;
    await route.continue();
  });
  await page.goto("/chat", { waitUntil: "commit" });
  await page.getByRole("button", { name: "Settings" }).click();
  const share = page.getByRole("checkbox", { name: "Let the chat use my practice results" });
  await expect(share).toBeDisabled();
  sendScripts();
  await share.click();
  await expect(share).toBeChecked();
  await expect
    .poll(async () => (await (await page.request.get("/api/chats")).json()).settings.share_results)
    .toBe(true);
});

test("a student stops an answer, tries again and rates it", async ({ page }) => {
  await page.request.post("/api/chats/turn-on", { headers });
  await page.goto("/chat");
  const stop = page.getByRole("button", { name: "Stop", exact: true });
  await field(page, "Your message").fill("What is a cell?");
  // Clicking twice sends once, and does not stop the answer.
  await send(page).dblclick();
  expect(await page.evaluate(() => getSelection()?.toString())).toBe("");
  await expect(messages(page).getByText("This is a practice answer.")).toBeVisible();
  await expect(stop).toBeEnabled();
  await stop.click();
  await expect(messages(page).getByText("You stopped this answer.")).toBeVisible();
  await expect(messages(page).locator("pre")).toHaveCount(0);
  await expect(copies(page)).toHaveCount(1);
  await expectGoodPage(page);

  await page.getByRole("button", { name: "Try again", exact: true }).click();
  await expect(messages(page).locator("pre")).toContainText("Hello, VIDYORA");
  await expect(copies(page)).toHaveCount(1);
  await expect(messages(page).getByText("You stopped this answer.")).toHaveCount(0);
  await expect(messages(page).getByRole("heading", { level: 2 })).toHaveCount(1);

  // Stopping the second try keeps the answer that was there.
  await page.getByRole("button", { name: "Try again", exact: true }).click();
  await stop.click();
  await expect(page.getByRole("button", { name: "Try again", exact: true })).toBeVisible();
  await expect(messages(page).locator("pre")).toContainText("Hello, VIDYORA");

  const good = messages(page).getByRole("button", { name: "Helpful", exact: true });
  const bad = messages(page).getByRole("button", { name: "Not helpful", exact: true });
  await good.click();
  await expect(good).toHaveAttribute("aria-pressed", "true");
  await bad.click();
  await expect(bad).toHaveAttribute("aria-pressed", "true");
  await expect(good).toHaveAttribute("aria-pressed", "false");
  await expectGoodPage(page);
  await page.reload();
  await expect(bad).toHaveAttribute("aria-pressed", "true");
  await bad.click();
  await expect(bad).toHaveAttribute("aria-pressed", "false");
});
