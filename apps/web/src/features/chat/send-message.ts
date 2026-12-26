import type { ApiFailure } from "@/lib/api";

export type Sent = { ok: true; chatId: string } | ApiFailure;

const failure = (code: string, message: string): ApiFailure => ({ ok: false, code, message, fields: [] });
const NO_CONNECTION = failure("no_connection", "VIDYORA could not be reached. Check your connection and try again.");
const CUT_OFF = failure(
  "cut_off",
  "The connection stopped during the answer. VIDYORA may still finish it, so open this chat again in a minute before you resend.",
);

/** Sends a message and passes on the answer piece by piece. Never throws. */
export async function sendMessage(
  message: { chat_id: string | null; text: string },
  onText: (text: string) => void,
  signal: AbortSignal,
): Promise<Sent> {
  let started = false;
  try {
    const response = await fetch("/api/chats/messages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(message),
      signal,
    });
    if (!response.ok || !response.body) {
      const error = await response.json();
      return typeof error?.message === "string" ? failure(String(error.code), error.message) : NO_CONNECTION;
    }
    started = true;
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let waiting = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return CUT_OFF;
      const lines = (waiting + value).split("\n");
      waiting = lines.pop() ?? "";
      for (const line of lines) {
        if (!line) continue; // an empty line only keeps the connection open
        const event = JSON.parse(line);
        if (event.type === "text") onText(event.text);
        else if (event.type === "done") return { ok: true, chatId: event.chat_id };
        else return failure(event.code, event.message);
      }
    }
  } catch {
    return started ? CUT_OFF : NO_CONNECTION;
  }
}
