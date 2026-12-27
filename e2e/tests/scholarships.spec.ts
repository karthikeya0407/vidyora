import { expect, test } from "@playwright/test";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };

test("a student finds scholarships that fit, and private answers stay in the browser", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.request.put("/api/profile/place", { headers, data: { country_code: "IN", region: "Telangana", city: null } });
  await page.request.put("/api/profile/studies", {
    headers,
    data: { education_level: "undergraduate", education_detail: null, stream: null, subjects: [] },
  });
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Scholarships", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Scholarships" })).toBeVisible();
  await expect(field(page, "What are you studying?")).toHaveValue("undergraduate");
  await expect(field(page, "Your state")).toHaveValue("Telangana");
  await expect(page.getByRole("status").filter({ hasText: /scholarships may fit you, (\d+|none) open now/ })).toBeVisible();
  const named = (name: string | RegExp) => page.getByRole("heading", { level: 3, name });
  await expect(named(/Telangana post-matric/)).toBeVisible();
  await expect(named(/Ishan Uday/)).toHaveCount(0);
  await expect(named("National Means-cum-Merit Scholarship")).toHaveCount(0);
  await expectGoodPage(page);

  const sent: string[] = [];
  page.on("request", (one) => sent.push(one.url()));
  const address = page.url();
  await page.getByText("Which of these are true for you?").click();
  await page.getByLabel("Scheduled Tribe").check();
  await expect(page.getByText("(1 ticked)")).toBeVisible();
  await expect(named(/Scheduled Tribe students/).first()).toBeVisible();
  await expect(named(/for girls/)).toHaveCount(0);
  await expect(named(/college and university students/)).toBeVisible();
  await page.getByText(/^Who can apply: Central scholarship/).click();
  await expect(page.getByText(/80th percentile/)).toBeVisible();
  await expect(page.getByRole("link", { name: /^Official rules.*Central scholarship/ })).toHaveAttribute(
    "href",
    /^https:\/\/scholarships\.gov\.in\//,
  );
  await expectGoodPage(page);
  expect(sent.filter((url) => url.includes("/api/"))).toEqual([]);
  expect(page.url()).toBe(address);

  await field(page, "Your state").selectOption("Assam");
  await expect(named(/Ishan Uday/)).toBeVisible();
  await expect(named(/Telangana/)).toHaveCount(0);
});

test("a saved scholarship shows its last date in the plan", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/scholarships");
  await expect(page.getByText(/VIDYORA then keeps its name in your account/)).toBeVisible();
  const save = page.getByRole("button", { name: /^Save ?: / }).first();
  const title = (await save.innerText()).replace(/^Save\s*:\s*/, "");
  const button = page.getByRole("button", { name: title });
  await page.route("**/api/scholarships/**", (route) => route.abort());
  await button.click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(button).toHaveAttribute("aria-pressed", "false");
  await page.unroute("**/api/scholarships/**");
  await button.click();
  await expect(button).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("VIDYORA could not be reached.")).toHaveCount(0);
  await expectGoodPage(page);

  await page.goto("/plan");
  const saved = page.getByRole("region", { name: "Scholarships you saved" });
  await expect(saved.getByText(title, { exact: true })).toBeVisible();
  await expect(saved.getByText(/^(Last date|Closed)/)).toBeVisible();
  await expectGoodPage(page);
  await saved.getByRole("button", { name: /^Remove/ }).click();
  await expect(saved).toHaveCount(0);
  await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
});
