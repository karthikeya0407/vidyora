import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { Activity } from "react";
import { afterEach, expect, test, vi } from "vitest";
import { Conversation } from "./conversation";
import { sendMessage, type Sent } from "./send-message";

vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: vi.fn(), refresh: vi.fn() }) }));
vi.mock("./send-message", () => ({ sendMessage: vi.fn() }));

afterEach(cleanup);

const page = (mode: "visible" | "hidden", chatId: string | null = null) => (
  <Activity mode={mode}>
    <Conversation chatId={chatId} turns={[]} start="" ideas={["Teach me"]} practice />
  </Activity>
);

/** Asks a question that is still being answered. */
function askSomething() {
  window.matchMedia = vi.fn(() => ({ matches: false })) as never;
  let signal!: AbortSignal;
  let write!: (text: string) => void;
  vi.mocked(sendMessage).mockImplementation((_message, onText, given) => {
    [write, signal] = [onText, given];
    return new Promise<Sent>(() => {});
  });
  const { rerender } = render(page("visible"));
  fireEvent.click(screen.getByRole("button", { name: "Teach me" }));
  return { rerender, signal, write };
}
const wait = () => act(() => new Promise((done) => setTimeout(done, 20)));

test("a page that is hidden for only a moment keeps the message", async () => {
  const { rerender, signal, write } = askSomething();
  rerender(page("hidden"));
  rerender(page("visible"));
  await wait();
  expect(signal.aborted).toBe(false);
  act(() => write("Hello"));
  expect(await screen.findByText("Hello")).toBeTruthy();
});

test("leaving the page or opening another chat stops the reading", async () => {
  const left = askSomething();
  left.rerender(page("hidden"));
  await wait();
  expect(left.signal.aborted).toBe(true);
  cleanup();

  const moved = askSomething();
  moved.rerender(page("visible", "another-chat"));
  await wait();
  expect(moved.signal.aborted).toBe(true);
  expect(screen.queryByRole("heading", { level: 2 })).toBeNull();
});

test("stopping before the answer has an id still stops it, and gives the question back", async () => {
  window.matchMedia = vi.fn(() => ({ matches: false })) as never;
  const fetched = vi.fn<typeof fetch>(async () => new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetched);
  let start!: (id: string) => void;
  let end!: (sent: Sent) => void;
  vi.mocked(sendMessage).mockImplementation((_message, _onText, _signal, onStart) => {
    start = onStart!;
    return new Promise((done) => (end = done));
  });
  render(page("visible"));
  fireEvent.click(screen.getByRole("button", { name: "Teach me" }));
  // The second click of a double click does not count.
  fireEvent.click(screen.getByRole("button", { name: "Stop" }), { detail: 2 });
  act(() => start("too-early"));
  expect(fetched).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Stop" }), { detail: 1 });
  expect(fetched.mock.calls[0][0]).toBe("/api/chats/stop");
  await act(async () => end({ ok: true, chatId: null }));
  expect(screen.getByRole<HTMLTextAreaElement>("textbox").value).toBe("Teach me");

  fetched.mockClear();
  fireEvent.click(screen.getByRole("button", { name: "Send" }));
  fireEvent.click(screen.getByRole("button", { name: "Stop" }));
  expect(fetched).not.toHaveBeenCalled();
  act(() => start("a1"));
  expect(JSON.parse(fetched.mock.calls[0][1]!.body as string)).toEqual({ answer_id: "a1" });
  vi.unstubAllGlobals();
});
