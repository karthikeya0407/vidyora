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

/** Opens a page from the student's menu. Below 1024 pixels a button shows the menu first. */
export async function openFromMenu(page: Page, name: string) {
  if (page.viewportSize()!.width < 1024) await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("link", { name, exact: true }).filter({ visible: true }).click();
}

/** No detectable accessibility problems, and nothing wider than the screen. */
export async function expectGoodPage(page: Page) {
  await page.waitForLoadState("networkidle");
  const { violations } = await new AxeBuilder({ page }).exclude("nextjs-portal").analyze();
  expect(violations.map((problem) => `${problem.id}: ${problem.nodes[0].target}`)).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
}

/** A small real PDF with one line of text on each page. */
export function makePdf(lines: string[], padding = 0) {
  const kids = lines.map((_, index) => `${4 + index * 2} 0 R`).join(" ");
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    `<< /Type /Pages /Kids [${kids}] /Count ${lines.length} >>`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ...lines.flatMap((line, index) => {
      const drawing = `BT /F1 24 Tf 60 700 Td (${line}) Tj ET`;
      return [
        `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents ${5 + index * 2} 0 R >>`,
        `<< /Length ${drawing.length} >>\nstream\n${drawing}\nendstream`,
      ];
    }),
    `<< /Length ${padding} >>\nstream\n${"x".repeat(padding)}\nendstream`,
  ];
  let text = "%PDF-1.7\n";
  const starts = objects.map((object, index) => {
    const start = text.length;
    text += `${index + 1} 0 obj\n${object}\nendobj\n`;
    return start;
  });
  const table = starts.map((start) => `${String(start).padStart(10, "0")} 00000 n \n`).join("");
  const size = objects.length + 1;
  text += `xref\n0 ${size}\n0000000000 65535 f \n${table}trailer\n<< /Size ${size} /Root 1 0 R >>\nstartxref\n${text.length}\n%%EOF`;
  return Buffer.from(text, "latin1");
}

export async function choosePdf(page: Page, name: string, buffer: Buffer) {
  // A person can only choose a file once this button works.
  await expect(page.getByRole("button", { name: "Add a PDF" })).toBeEnabled();
  await page.locator("input[type=file]").setInputFiles({ name, mimeType: "application/pdf", buffer });
}
