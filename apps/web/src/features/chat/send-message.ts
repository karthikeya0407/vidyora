import type { ApiFailure } from "@/lib/api";
import { base64 } from "@/lib/jpeg";
import { readAnswer } from "@/lib/read-answer";
import type { PagesToSend, Way } from "./chat";

/** The chat's id is empty if the student stopped the answer and nothing was saved. */
export type Sent = { ok: true; chatId: string | null } | ApiFailure;

export type Message = {
  chat_id: string | null;
  text: string;
  way: Way | null;
  /** The answer to replace. Without it, this is a new message. */
  again?: string;
  pdf?: PagesToSend | null;
  photos?: string[];
};

const CUT_OFF =
  "The connection stopped during the answer. VIDYORA may still finish it, so open this chat again in a minute before you resend.";

/** Sends a message and passes on the answer piece by piece. Never throws. */
export async function sendMessage(
  { chat_id, text, way, again, pdf, photos }: Message,
  onText: (text: string) => void,
  signal: AbortSignal,
  onStart?: (answerId: string) => void,
): Promise<Sent> {
  const [path, body] = again
    ? [`/chats/${chat_id}/again`, { turn_id: again, way }]
    : [
        "/chats/messages",
        {
          chat_id,
          text,
          way,
          ...(pdf && { pdf: { pdf_id: pdf.pdf_id, pages: pdf.pages } }),
          ...(photos?.length && { photos: photos.map(base64) }),
        },
      ];
  const result = await readAnswer<{ chat_id: string | null }>(path, body, onText, signal, CUT_OFF, onStart);
  return result.ok ? { ok: true, chatId: result.done.chat_id } : result;
}
