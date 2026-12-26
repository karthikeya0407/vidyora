import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { AnswerText } from "./answer-text";
import { sendMessage } from "./send-message";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const show = (text: string) => render(<AnswerText>{text}</AnswerText>).container;

test("shows lessons with maths, tables and code", () => {
  const page = show("## Speed\n\nUse $$v = d/t$$ here.\n\n$$\n\\frac{1}{2}\n$$\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```python\nprint(1)\n```");
  expect(page.querySelector("h3")?.textContent).toBe("Speed");
  expect(page.querySelectorAll(".katex")).toHaveLength(2);
  expect(page.querySelector(".katex-display")?.getAttribute("tabindex")).toBe("0");
  expect(page.querySelectorAll("td")).toHaveLength(2);
  expect(page.querySelector("pre code")?.textContent).toContain("print(1)");
});

test("never makes links, pictures or HTML from an answer", () => {
  const page = show(
    '[Win](javascript:alert(1)) https://evil.example ![x](https://evil.example/a.png) <img src=x onerror="alert(1)"> <script>alert(1)</script> $$\\href{javascript:alert(1)}{x}$$',
  );
  expect(page.querySelector("a, img, script, iframe")).toBeNull();
  expect(page.textContent).toContain("Win");
});

test("prices are not mistaken for maths", () => {
  expect(show("It costs $5 or $10.").querySelector(".katex")).toBeNull();
});

function backendSends(pieces: string[], breaks = false) {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const piece of pieces) controller.enqueue(encoder.encode(piece));
      if (breaks) controller.error(new Error("lost"));
      else controller.close();
    },
  });
  vi.stubGlobal("fetch", vi.fn(async () => new Response(body)));
}

async function send() {
  const heard: string[] = [];
  const result = await sendMessage({ chat_id: null, text: "Hi", way: null }, (text) => heard.push(text), new AbortController().signal);
  return { heard: heard.join(""), result };
}

test("reads an answer that arrives cut into odd pieces", async () => {
  backendSends(['{"type":"te', 'xt","text":"Hel"}\n\n{"type":"text","text":"lo"}\n{"type":', '"done","chat_id":"c1"}\n']);
  expect(await send()).toEqual({ heard: "Hello", result: { ok: true, chatId: "c1" } });
});

test("says so when an answer fails or stops halfway", async () => {
  backendSends(['{"type":"error","code":"ai_declined","message":"No."}\n']);
  expect((await send()).result).toMatchObject({ ok: false, message: "No." });
  backendSends(['{"type":"text","text":"Hel"}\n']);
  expect((await send()).result).toMatchObject({ code: "cut_off" });
});

test("shows the backend's reason when a message is refused", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => Response.json({ code: "ai_month_full", message: "Try next month." }, { status: 429 })));
  expect((await send()).result).toMatchObject({ code: "ai_month_full", message: "Try next month." });
  vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new Error("offline"))));
  expect((await send()).result).toMatchObject({ code: "no_connection" });
});
