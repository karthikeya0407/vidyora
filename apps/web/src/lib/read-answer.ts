import type { ApiFailure } from "./api";

const failure = (code: string, message: string): ApiFailure => ({ ok: false, code, message, fields: [] });
const NO_CONNECTION = failure("no_connection", "VIDYORA could not be reached. Check your connection, or try again in a minute.");

/** Asks for an answer that arrives while it is being written, and passes it on piece by piece. Never throws. */
export async function readAnswer<Done = unknown>(
  path: string,
  body: object,
  onText: (text: string) => void,
  signal: AbortSignal,
  whenCutOff: string,
  /** Hears the id that can be used to stop the answer. */
  onStart?: (answerId: string) => void,
): Promise<{ ok: true; done: Done } | ApiFailure> {
  const cutOff = failure("cut_off", whenCutOff);
  let started = false;
  try {
    const response = await fetch(`/api${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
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
      if (done) return cutOff;
      const lines = (waiting + value).split("\n");
      waiting = lines.pop() ?? "";
      for (const line of lines) {
        if (!line) continue; // an empty line only keeps the connection open
        const event = JSON.parse(line);
        if (event.type === "text") onText(event.text);
        else if (event.type === "started") onStart?.(event.answer_id);
        else if (event.type === "done") return { ok: true, done: event };
        else return failure(event.code, event.message);
      }
    }
  } catch {
    return started ? cutOff : NO_CONNECTION;
  }
}
