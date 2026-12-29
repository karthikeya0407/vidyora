/**
 * Holds the last words in this tab while a page reloads. The reloaded page can be read before the
 * save that was sent on leaving arrives, and would then show older words.
 */
const KEY = "vidyora-unsaved";
const LONGEST = 60_000; // milliseconds: long enough for a slow reload, too short to bring back old words

type Held = { path: string; value: unknown; at: number };

export function hold(path: string, value: object) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ path, value, at: Date.now() } satisfies Held));
  } catch {
    // Storage can be full or switched off. The save itself was still sent.
  }
}

/** Gives the held words back once, and only to the page they were typed on. */
export function takeBack<T>(path: string): T | null {
  try {
    const held = JSON.parse(sessionStorage.getItem(KEY) ?? "null") as Held | null;
    if (held?.path !== path) return null;
    forget();
    return Date.now() - held.at < LONGEST ? (held.value as T) : null;
  } catch {
    return null;
  }
}

/** Also called when someone logs in, so nobody sees another person's words. */
export function forget() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // Nothing was held.
  }
}
