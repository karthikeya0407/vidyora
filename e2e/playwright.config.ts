import { defineConfig, devices } from "@playwright/test";

// Uses the Microsoft Edge that comes with Windows, so no extra browser is downloaded.
const edge = { channel: "msedge" };

export default defineConfig({
  testDir: "./tests",
  globalTeardown: "./remove-test-accounts.ts",
  fullyParallel: true,
  workers: 2,
  reporter: "list",
  use: { baseURL: "http://localhost:3100", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Edge"], ...edge } },
    { name: "phone", use: { ...devices["Pixel 7"], ...edge } },
  ],
  webServer: {
    command: "npm --prefix ../apps/web run dev",
    url: "http://localhost:3100",
    reuseExistingServer: true,
  },
});
