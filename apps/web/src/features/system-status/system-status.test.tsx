import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { SystemStatus } from "./system-status";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function backendAnswers(body: unknown, status = 200) {
  vi.stubGlobal("fetch", vi.fn(async () => Response.json(body, { status })));
}

test("shows every part working", async () => {
  backendAnswers({ status: "ok", database: "ok" });
  render(<SystemStatus />);
  await waitFor(() => expect(screen.getAllByText("Working")).toHaveLength(3));
});

test("shows a stopped database and how to fix it", async () => {
  backendAnswers({ status: "unavailable", database: "unavailable" }, 503);
  render(<SystemStatus />);
  expect(await screen.findByText(/database has stopped/)).toBeTruthy();
  expect(screen.getAllByText("Working")).toHaveLength(2);
});

test("shows a missing database update", async () => {
  backendAnswers({ status: "unavailable", database: "needs_migration" }, 503);
  render(<SystemStatus />);
  expect(await screen.findByText(/latest structure/)).toBeTruthy();
});

test.each([
  ["no answer", () => Promise.reject(new TypeError("failed"))],
  ["an error page", async () => new Response("Internal Server Error", { status: 500 })],
  ["an unexpected answer", async () => Response.json(null)],
])("does not claim the database works after %s", async (_name, fetchMock) => {
  vi.stubGlobal("fetch", vi.fn(fetchMock));
  render(<SystemStatus />);
  expect(await screen.findByText(/backend is not answering/)).toBeTruthy();
  expect(screen.getByText("Cannot be checked")).toBeTruthy();
});
