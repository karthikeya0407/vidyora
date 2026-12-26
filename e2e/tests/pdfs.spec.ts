import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

/** A small real PDF with one line of text on each page. */
function makePdf(lines: string[], padding = 0) {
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

async function choose(page: Page, name: string, buffer: Buffer) {
  // A person can only choose a file once this button works.
  await expect(page.getByRole("button", { name: "Add a PDF" })).toBeEnabled();
  await page.locator("input[type=file]").setInputFiles({ name, mimeType: "application/pdf", buffer });
}
const sheet = (page: Page) => page.locator("[data-page]").filter({ visible: true });
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });

test("a student reads a PDF, writes notes and carries on where they stopped", async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  await page.goto("/learn");
  await page.getByRole("link", { name: "Your PDFs" }).click();
  await expect(page.getByText("You haven’t added a PDF yet.")).toBeVisible();
  await expectGoodPage(page);

  const pdf = makePdf(["The cell", "The nucleus", "The membrane"]);
  await choose(page, "Biology notes.pdf", pdf);
  await expect(page.getByRole("heading", { level: 1, name: "Biology notes" })).toBeVisible();
  await expect(sheet(page)).toContainText("The cell");
  // The page is really drawn, not just its hidden words.
  const dark = await sheet(page).locator("canvas").evaluate((canvas: HTMLCanvasElement) => {
    const { data } = canvas.getContext("2d")!.getImageData(0, 0, canvas.width, canvas.height);
    return data.filter((value, index) => index % 4 === 0 && value < 100).length;
  });
  expect(dark).toBeGreaterThan(50);
  await expectGoodPage(page);

  await button(page, "Next page").click();
  await expect(sheet(page)).toContainText("The nucleus");
  await field(page, "New note on page 2").fill("Holds the DNA\nLearn this");
  await button(page, "Save note").click();
  await expect(page.getByText("Holds the DNA")).toBeVisible();
  await button(page, "Larger").click();
  await expect(sheet(page)).toHaveAttribute("data-page", "2");
  await expectGoodPage(page);
  const kept = page.waitForResponse("**/place");
  await page.getByRole("textbox", { name: "Page", exact: true }).fill("99");
  await page.keyboard.press("Enter");
  await expect(sheet(page)).toContainText("The membrane");
  await expect(button(page, "Next page")).toBeDisabled();
  expect((await kept).status()).toBe(204);

  await page.goto("/learn/pdfs");
  await expect(page.getByText("Page 3 of 3")).toBeVisible();
  await expectGoodPage(page);
  await page.getByRole("link", { name: "Biology notes" }).click();
  await expect(sheet(page)).toContainText("The membrane");
  await button(page, "Page 2").click();
  await expect(sheet(page)).toContainText("The nucleus");

  await button(page, "Change this note on page 2").click();
  await field(page, "Note on page 2").fill("Holds the genes");
  await button(page, "Save changes").click();
  await expect(page.getByText("Holds the genes")).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download this PDF" }).click();
  expect(await readFile(await (await download).path())).toEqual(pdf);

  await button(page, "Delete this note on page 2").click();
  await button(page, "Delete for good").click();
  await expect(page.getByText("Holds the genes")).toHaveCount(0);
  await button(page, "Delete this PDF").click();
  await expectGoodPage(page);
  await button(page, "Delete").click();
  await expect(page.getByText("You haven’t added a PDF yet.")).toBeVisible();
});

test("wrong, damaged and very large files are explained", async ({ page, request }) => {
  test.slow();
  await logInAsNewStudent(page, request);
  await page.goto("/learn/pdfs");
  await choose(page, "photo.pdf", Buffer.from("not a pdf"));
  await expect(page.getByText("This file is not a PDF.")).toBeVisible();
  await choose(page, "huge.pdf", Buffer.alloc(20 * 1024 * 1024 + 1));
  await expect(page.getByText("This PDF is larger than 20 MB.")).toBeVisible();
  await expectGoodPage(page);
  await choose(page, "damaged.pdf", Buffer.from("%PDF-1.7\nrubbish"));
  await expect(page.getByText("This PDF is damaged and can’t be opened.")).toBeVisible();

  await page.goto("/learn/pdfs");
  await choose(page, "large.pdf", makePdf(["A large book"], 19 * 1024 * 1024));
  // Handing over a file this large can take the test browser several seconds.
  await expect(sheet(page)).toContainText("A large book", { timeout: 30_000 });
});
