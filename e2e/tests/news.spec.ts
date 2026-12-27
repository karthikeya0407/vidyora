import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

// The words on real websites change every day, so this only checks what is always true.
test("a student reads news from official websites", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "News", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "News" })).toBeVisible();
  const websites = page.getByRole("region", { name: "Where the news comes from" });
  await expect(websites.getByRole("listitem")).toHaveCount(3);
  await expect(websites.getByRole("link", { name: /National Testing Agency/ })).toHaveAttribute(
    "href",
    "https://nta.ac.in/NoticeBoardArchive",
  );
  await expect(page.getByRole("status").filter({ hasText: /notices? from the last 60 days|no news yet/ })).toBeVisible();
  await expectGoodPage(page);

  const search = field(page, "Search the titles");
  test.skip(!(await search.isVisible()), "the news reader has not reached any website yet");
  const notices = page.getByRole("link", { name: /opens in a new tab/ }).filter({ hasNotText: "website (opens" });
  for (const link of await notices.all())
    expect(await link.getAttribute("href")).toMatch(
      /^https:\/\/(nta\.ac\.in|www\.aicte\.gov\.in|www\.nasa\.gov|science\.nasa\.gov)\//,
    );
  await search.fill("zzzz nothing");
  await expect(page.getByText("No title matches. Try fewer words or choose all news.")).toBeVisible();
  await expect(notices).toHaveCount(0);
  await expectGoodPage(page);
  await search.fill("");
  await expect(notices.first()).toBeVisible();
});
