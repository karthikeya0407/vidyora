import { expect, test, type Page } from "@playwright/test";
import { expectGoodPage, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };

/** Picks the first option everywhere, so some answers are right. */
async function takeTest(page: Page, subject: string) {
  const id = (await (await page.request.post("/api/practice/tests", { headers, data: { subject } })).json()).id;
  const { questions } = await (await page.request.get(`/api/practice/tests/${id}`)).json();
  for (const { id: question } of questions) {
    await page.request.put(`/api/practice/tests/${id}/answer`, { headers, data: { question, choice: 0 } });
  }
  await page.request.post(`/api/practice/tests/${id}/finish`, { headers });
}

test("the Skill Passport gives a level only after enough answers and shows the proof", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/dashboard");
  await page.getByRole("link", { name: "Skills", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Skill Passport" })).toBeVisible();
  await expect(page.getByText("No level yet")).toHaveCount(4);
  await expect(page.getByText("No finished steps yet.")).toBeVisible();
  await expectGoodPage(page);

  await takeTest(page, "maths");
  await page.reload();
  await expect(page.getByText(/of 10 right in your last tests\. Answer 10 more to see your level\./)).toBeVisible();
  await expect(page.getByText("No level yet")).toHaveCount(4);

  await takeTest(page, "maths");
  await page.request.put("/api/roadmap/doctor/steps/subjects", { headers, data: { status: "done" } });
  await page.reload();
  await expect(page.getByText("No level yet")).toHaveCount(3);
  await expect(page.getByRole("heading", { name: "Doctor" })).toBeVisible();
  await page.getByText("See the proof").click();
  await expect(page.getByRole("link", { name: /^Short test, / })).toHaveCount(2);
  await expectGoodPage(page);
  await page.getByRole("link", { name: /^Short test, / }).first().click();
  await expect(page.getByRole("heading", { level: 1, name: "Maths results" })).toBeVisible();
});
