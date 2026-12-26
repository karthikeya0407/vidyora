import type { ApiFailure } from "@/lib/api";
import { readAnswer } from "@/lib/read-answer";
import type { Way } from "./chat";

export type Sent = { ok: true; chatId: string } | ApiFailure;

const CUT_OFF =
  "The connection stopped during the answer. VIDYORA may still finish it, so open this chat again in a minute before you resend.";

/** Sends a message and passes on the answer piece by piece. Never throws. */
export async function sendMessage(
  message: { chat_id: string | null; text: string; way: Way | null },
  onText: (text: string) => void,
  signal: AbortSignal,
): Promise<Sent> {
  const result = await readAnswer<{ chat_id: string }>("/chats/messages", message, onText, signal, CUT_OFF);
  return result.ok ? { ok: true, chatId: result.done.chat_id } : result;
}
