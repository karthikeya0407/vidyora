import { afterEach, expect, test, vi } from "vitest";
import { forget, hold, takeBack } from "./unsaved";

afterEach(() => {
  vi.useRealTimers();
  sessionStorage.clear();
});

test("words come back once, and only on their own page", () => {
  hold("/resume", { name: "Asha" });
  expect(takeBack("/projects/plane")).toBeNull();
  expect(takeBack("/resume")).toEqual({ name: "Asha" });
  expect(takeBack("/resume")).toBeNull();
});

test("old, forgotten and damaged words stay away", () => {
  vi.useFakeTimers();
  hold("/resume", { name: "Asha" });
  vi.advanceTimersByTime(61_000);
  expect(takeBack("/resume")).toBeNull();
  hold("/resume", { name: "Asha" });
  forget();
  expect(takeBack("/resume")).toBeNull();
  sessionStorage.setItem("vidyora-unsaved", "{");
  expect(takeBack("/resume")).toBeNull();
});
