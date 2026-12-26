import AxeBuilder from "@axe-core/playwright";
import { expect, type APIRequestContext, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";

const MAILBOX = "http://localhost:8025/api/v1";
export const PASSWORD = "maple river candle";

export const newEmail = () => `e2e-${randomUUID()}@example.com`;

// Next.js keeps the previous page hidden for a quick "Back", so look only at visible fields.
export const field = (page: Page, label: string) => page.getByLabel(label, { exact: true }).filter({ visible: true });

async function emailedLink(request: APIRequestContext, to: string, subject: string): Promise<string> {
  let id = "";
  await expect(async () => {
    const query = encodeURIComponent(`to:"${to}" subject:"${subject}"`);
    const found = await (await request.get(`${MAILBOX}/search?query=${query}`)).json();
    id = found.messages[0].ID;
  }).toPass({ timeout: 10_000 });
  const mail = await (await request.get(`${MAILBOX}/message/${id}`)).json();
  return mail.Text.match(/http\S+#\S+/)[0];
}

export async function openEmailedLink(page: Page, request: APIRequestContext, to: string, subject: string) {
  await page.goto(await emailedLink(request, to, subject));
}

/** Creates a confirmed account and logs this browser in, without clicking through the forms. */
export async function logInAsNewStudent(page: Page, request: APIRequestContext) {
  const email = newEmail();
  const headers = { origin: "http://localhost:3100" };
  const details = { display_name: "Asha", email, password: PASSWORD, birth_date: "2000-01-15" };
  await page.request.post("/api/auth/register", { headers, data: details });
  const token = (await emailedLink(request, email, "Confirm your email")).split("#")[1];
  const response = await page.request.post("/api/auth/verify-email", { headers, data: { token, password: PASSWORD } });
  expect(response.ok()).toBe(true);
  return email;
}

/** No detectable accessibility problems, and nothing wider than the screen. */
export async function expectGoodPage(page: Page) {
  await page.waitForLoadState("networkidle");
  const { violations } = await new AxeBuilder({ page }).exclude("nextjs-portal").analyze();
  expect(violations.map((problem) => `${problem.id}: ${problem.nodes[0].target}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}
