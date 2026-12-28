import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const TITLE = "HTML, a full course";

test("a student finds a video, plays it here and saves it", async ({ page, request }) => {
  // The tests must not depend on YouTube, so a small page stands in for its player.
  const asked: string[] = [];
  await page.route(/youtube|ytimg|google/, (route) => {
    asked.push(route.request().url());
    return route.fulfill({ contentType: "text/html", body: "<title>Player</title><p>The player</p>" });
  });
  await logInAsNewStudent(page, request);
  await page.request.post("/api/careers/web-developer/goal", { headers });

  await page.goto("/learn");
  await field(page, "Type").selectOption({ label: "Videos" });
  await page.getByRole("button", { name: "Show", exact: true }).click();
  await expect(page).toHaveURL(/kind=video/);
  await expectGoodPage(page);
  await page.getByRole("link", { name: TITLE }).click();
  await expect(page.getByRole("heading", { level: 1, name: TITLE })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open on YouTube" })).toHaveAttribute("href", "https://www.youtube.com/watch?v=pQN-pnXPaVg");
  await expectGoodPage(page);
  expect(asked).toEqual([]);

  await page.getByRole("button", { name: "Play the video" }).click();
  await expect(page.frameLocator("iframe").getByText("The player")).toBeVisible();
  expect(asked).toEqual(["https://www.youtube-nocookie.com/embed/pQN-pnXPaVg?autoplay=1&rel=0"]);

  const saved = page.waitForResponse("**/api/library/video-html/saved");
  await page.getByRole("button", { name: `: ${TITLE}` }).click();
  expect((await saved).status()).toBe(204);

  // Leaving stops the video, also when the browser keeps the page for later.
  await page.getByRole("link", { name: "Videos for your goal" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Learn" })).toBeVisible();
  await expect(page.locator("iframe")).toHaveCount(0);
  await page.goto("/learn?career=&saved=yes");
  await expect(page.getByRole("link", { name: TITLE })).toBeVisible();

  await page.goto("/roadmap");
  await expect(page.getByRole("link", { name: `${TITLE} (video)` }).first()).toHaveAttribute("href", "/learn/videos/video-html");
});
