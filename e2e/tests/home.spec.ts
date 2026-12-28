import { expect, test } from "@playwright/test";
import { expectGoodPage } from "./helpers";

test("the home page changes shape, pauses, and leads to registration", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Every dream deserves a roadmap.");
  await expectGoodPage(page);

  const learn = page.getByRole("button", { name: "Learn" });
  await learn.click();
  await expect(learn).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Pause motion" }).click();
  await expect(page.getByRole("button", { name: "Play motion" })).toBeVisible();

  await page.getByRole("button", { name: "Menu" }).click();
  await expect(page.getByRole("link", { name: "System status" })).toBeVisible();
  await expectGoodPage(page);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("link", { name: "System status" })).toBeHidden();

  await page.getByRole("link", { name: "Create your account" }).click();
  await expect(page).toHaveURL(/\/register$/);
});

test("the home page works without 3D graphics and with less motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  const crashes: Error[] = [];
  page.on("pageerror", (error) => crashes.push(error));
  await page.goto("/");
  await page.getByRole("button", { name: "Build" }).click();
  await expect(page.getByRole("button", { name: "Pause motion" })).toHaveCount(0);
  await expectGoodPage(page);
  expect(crashes).toEqual([]);
});

test("the system status page shows that everything is connected", async ({ page }) => {
  await page.goto("/status");
  await expect(page.getByText("Working", { exact: true })).toHaveCount(3);
  await expectGoodPage(page);
});

test("nothing is covered on the narrowest phones", async ({ page }) => {
  for (const width of [320, 360, 390]) {
    await page.setViewportSize({ width, height: 700 });
    await page.goto("/");
    const word = await page.getByRole("button", { name: "Evolve" }).boundingBox();
    const menu = await page.getByRole("button", { name: "Menu" }).boundingBox();
    expect(word!.x + word!.width).toBeLessThan(menu!.x);
  }
});

test("the headline never covers the text below it on a computer", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  for (const [width, height] of [[1024, 600], [1366, 640], [1536, 639], [1536, 730], [1920, 950], [2560, 1300]]) {
    await page.setViewportSize({ width: width!, height: height! });
    const title = (await page.locator(".home-title").boundingBox())!;
    const start = (await page.locator(".home-start").boundingBox())!;
    const login = (await page.locator(".home-login").boundingBox())!;
    expect(title.y + title.height, `${width}x${height}`).toBeLessThanOrEqual(start.y);
    expect(title.y, `${width}x${height}`).toBeGreaterThanOrEqual(login.y + login.height);
  }
});

test("a quick swipe changes the shape and a slow drag only turns it", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Pause motion" })).toBeVisible();
  const area = (await page.locator(".home-ring").boundingBox())!;
  const [x, y] = [area.x + area.width / 2, area.y + area.height / 2];
  const pressed = (name: string) =>
    expect(page.getByRole("button", { name })).toHaveAttribute("aria-pressed", "true");

  await page.getByRole("button", { name: "Learn" }).click();
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.waitForTimeout(500);
  await page.mouse.move(x - 90, y);
  await page.mouse.up();
  await pressed("Learn");

  // Real swipes are faster than an automated browser can be relied on to be, so the times are set by hand.
  await page.locator(".home-canvas").evaluate((canvas, from) => {
    canvas.setPointerCapture = () => {};
    const send = (type: string, clientX: number) =>
      canvas.dispatchEvent(
        new PointerEvent(type, { bubbles: true, isPrimary: true, pointerId: 1, clientX, clientY: from.y }),
      );
    send("pointerdown", from.x);
    send("pointermove", from.x - 80);
    send("pointerup", from.x - 80);
  }, { x, y });
  await pressed("Build");
});
