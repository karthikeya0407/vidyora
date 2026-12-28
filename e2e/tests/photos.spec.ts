import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { expectGoodPage, field, logInAsNewStudent } from "./helpers";

const headers = { origin: "http://localhost:3100" };
const PLACE = "SecretPlace";

/** A sample photo as a phone would save it: lying on its side, with the place hidden inside. */
async function phonePhoto() {
  const photo = await readFile("../apps/api/evals/pages/homework.jpg");
  const words = Buffer.from(`${PLACE}\0`);
  const details = Buffer.alloc(38);
  details.write("II*\0", 0, "latin1");
  details.writeUInt32LE(8, 4);
  details.writeUInt16LE(2, 8);
  // A description, then "turn me a quarter to the right".
  for (const [at, tag, type, count, value] of [
    [10, 0x010e, 2, words.length, 38],
    [22, 0x0112, 3, 1, 6],
  ]) {
    details.writeUInt16LE(tag, at);
    details.writeUInt16LE(type, at + 2);
    details.writeUInt32LE(count, at + 4);
    details.writeUInt32LE(value, at + 8);
  }
  const body = Buffer.concat([Buffer.from("Exif\0\0"), details, words]);
  const head = Buffer.from([0xff, 0xe1, 0, 0]);
  head.writeUInt16BE(body.length + 2, 2);
  return Buffer.concat([photo.subarray(0, 2), head, body, photo.subarray(2)]);
}

async function add(page: Page, ...files: { name: string; buffer: Buffer }[]) {
  await expect(page.getByRole("button", { name: "Add photos" })).toBeEnabled();
  await page
    .locator("input[type=file]")
    .setInputFiles(files.map((file) => ({ ...file, mimeType: "image/jpeg" })));
}

test.beforeEach(async ({ page, request }) => {
  await logInAsNewStudent(page, request);
  const { practice } = await (await page.request.get("/api/chats")).json();
  test.skip(!practice, "A real AI is connected. These tests must never spend money.");
  await page.request.post("/api/chats/turn-on", { headers });
  await page.goto("/chat");
});

test("a student sends a photo after agreeing, and its hidden details stay behind", async ({ page }) => {
  const send = page.getByRole("button", { name: "Send", exact: true });
  const chosen = page.getByRole("region", { name: "Photos to send" });
  const buffer = await phonePhoto();
  expect(buffer.includes(PLACE)).toBe(true);
  await add(page, { name: "a.jpg", buffer }, { name: "b.jpg", buffer });
  await expect(chosen.getByRole("img")).toHaveCount(2);
  await expect(chosen.getByRole("button", { name: "I agree, use my photos" })).toBeInViewport({ ratio: 1 });
  await expect(send).toBeDisabled();
  await expectGoodPage(page);
  await chosen.getByRole("button", { name: "Remove photo 2" }).click();
  await expect(chosen.getByRole("img")).toHaveCount(1);
  await chosen.getByRole("button", { name: "I agree, use my photos" }).click();
  await expectGoodPage(page);

  // A failed message keeps its photo.
  await page.route("**/api/chats/messages", (route) => route.abort());
  await send.click();
  await expect(page.getByText("VIDYORA could not be reached.")).toBeVisible();
  await expect(chosen.getByRole("img")).toHaveCount(1);
  await page.unroute("**/api/chats/messages");

  const sent = page.waitForRequest("**/api/chats/messages");
  await send.click();
  const { text, photos } = (await sent).postDataJSON();
  expect(text).toBe("Help me with this photo");
  expect(photos).toHaveLength(1);
  expect(Buffer.from(photos[0], "base64").includes(PLACE)).toBe(false);
  await expect(page).toHaveURL(/chat\?id=/);
  await expect(chosen).toHaveCount(0);

  await page.reload();
  const saved = page.getByRole("list", { name: "Your photos" }).getByRole("img");
  await expect(saved).toHaveCount(1);
  // It was turned the right way up before it was sent.
  await expect
    .poll(() => saved.evaluate((photo: HTMLImageElement) => photo.naturalWidth > photo.naturalHeight))
    .toBe(true);
  await expectGoodPage(page);

  // The same chat takes more photos, now without asking again.
  await add(page, { name: "a.jpg", buffer });
  await expect(chosen.getByRole("img")).toHaveCount(1);
  await field(page, "Your message").fill("And this one?");
  await expect(send).toBeEnabled();
  await send.click();
  await expect(saved).toHaveCount(2);
});

test("wrong files and too many photos are explained", async ({ page }) => {
  await add(page, { name: "a.jpg", buffer: Buffer.from("not a photo") });
  await expect(page.getByText("A photo could not be opened.")).toBeVisible();
  await expect(page.getByRole("region", { name: "Photos to send" })).toHaveCount(0);
  const buffer = await phonePhoto();
  await add(page, ...Array.from({ length: 6 }, (_, index) => ({ name: `${index}.jpg`, buffer })));
  await expect(page.getByText("A message can have at most 5 photos.")).toBeVisible();
  await expect(page.getByRole("region", { name: "Photos to send" }).getByRole("img")).toHaveCount(5);
  await expectGoodPage(page);
});
