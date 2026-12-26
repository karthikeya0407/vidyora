export type ApiFailure = { ok: false; code: string; message: string; fields: string[] };
export type ApiResult = { ok: true } | ApiFailure;

const NO_CONNECTION: ApiFailure = {
  ok: false,
  code: "no_connection",
  message: "VIDYORA could not be reached. Check your connection and try again.",
  fields: [],
};

/** Sends a form to the backend. Never throws, so every form can show what went wrong. */
export async function send(method: "POST" | "PUT", path: string, body: object = {}): Promise<ApiResult> {
  try {
    const response = await fetch(`/api${path}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (response.ok) {
      // Read to the end even though nobody needs it: an unread answer keeps its connection busy,
      // and browsers only allow about six at a time.
      await response.arrayBuffer();
      return { ok: true };
    }
    const error = await response.json();
    if (typeof error?.code !== "string" || typeof error?.message !== "string") return NO_CONNECTION;
    return { ok: false, code: error.code, message: error.message, fields: Object.keys(error.fields ?? {}) };
  } catch {
    return NO_CONNECTION;
  }
}

export const post = (path: string, body?: object) => send("POST", path, body);
export const put = (path: string, body: object) => send("PUT", path, body);
