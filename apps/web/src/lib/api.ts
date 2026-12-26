export type ApiFailure = { ok: false; code: string; message: string; fields: string[] };
export type ApiResult = { ok: true } | ApiFailure;

const NO_CONNECTION: ApiFailure = {
  ok: false,
  code: "no_connection",
  message: "VIDYORA could not be reached. Check your connection and try again.",
  fields: [],
};

async function call(method: "GET" | "POST" | "PUT", path: string, body?: BodyInit, headers?: Record<string, string>): Promise<{ ok: true; text: string } | ApiFailure> {
  try {
    const response = await fetch(`/api${path}`, { method, headers, body });
    // Read to the end even when nobody needs it: an unread answer keeps its connection busy,
    // and browsers only allow about six at a time.
    if (response.ok) return { ok: true, text: await response.text() };
    const error = await response.json();
    if (typeof error?.code !== "string" || typeof error?.message !== "string") return NO_CONNECTION;
    return { ok: false, code: error.code, message: error.message, fields: Object.keys(error.fields ?? {}) };
  } catch {
    return NO_CONNECTION;
  }
}

/** Sends a form to the backend. Never throws, so every form can show what went wrong. */
export async function send(method: "POST" | "PUT", path: string, body: object = {}): Promise<ApiResult> {
  const result = await call(method, path, JSON.stringify(body), { "Content-Type": "application/json" });
  return result.ok ? { ok: true } : result;
}

/** For what a part of the page needs only after it is opened. Pages themselves use lib/backend. */
export async function read<T>(path: string): Promise<{ ok: true; found: T } | ApiFailure> {
  const result = await call("GET", path);
  return result.ok ? { ok: true, found: JSON.parse(result.text) } : result;
}

/** Like the others, for when the backend answers with what it made. */
export async function create<T>(path: string, body: object | File): Promise<{ ok: true; made: T } | ApiFailure> {
  const isFile = body instanceof File;
  const result = await call("POST", path, isFile ? body : JSON.stringify(body), {
    "Content-Type": isFile ? "application/octet-stream" : "application/json",
    ...(isFile && { "X-File-Name": encodeURIComponent(body.name.slice(-300).toWellFormed()) }),
  });
  return result.ok ? { ok: true, made: JSON.parse(result.text) } : result;
}

export const post = (path: string, body?: object) => send("POST", path, body);
export const put = (path: string, body: object) => send("PUT", path, body);
