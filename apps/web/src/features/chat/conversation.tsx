"use client";

import { useRouter } from "next/navigation";
import { useDeferredValue, useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { SourceLink } from "@/features/careers/sources";
import { AnswerText } from "./answer-text";
import type { ChatTurn } from "./chat";
import { sendMessage } from "./send-message";

const LONGEST = 4000;

type Props = {
  chatId: string | null;
  turns: ChatTurn[];
  start: string;
  ideas: string[];
  left: number;
  aDay: number;
  practice: boolean;
};

/** A message on its way. It stays on the page until the saved copy has arrived. */
type Pending = { question: string; answer: string; before: number; savedIn: string | null };

export function Conversation({ chatId, turns, start, ideas, left, aDay, practice }: Props) {
  const id = useId();
  const router = useRouter();
  const [text, setText] = useState(start);
  const [pending, setPending] = useState<Pending | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [place, setPlace] = useState({ chatId, start });
  const reading = useRef<AbortController | null>(null);
  const newest = useRef<HTMLLIElement>(null);

  // Another chat was opened. A new chat that has just been given its address is still this one.
  if (place.chatId !== chatId || place.start !== start) {
    setPlace({ chatId, start });
    if (!pending?.savedIn || pending.savedIn !== chatId) {
      setPending(null);
      setText(start);
      setProblem(null);
    }
  }

  // Leaving only stops the reading. VIDYORA still finishes and saves the answer.
  // Next.js can keep this page hidden and show it again, so nothing may stay half done.
  useEffect(
    () => () => {
      reading.current?.abort();
      setPending(null);
    },
    [chatId],
  );

  // A longer chat opens at its newest question.
  const isLong = turns.length > 1;
  useEffect(() => {
    if (chatId && isLong) newest.current?.scrollIntoView({ block: "start" });
    // Only when a chat is opened, not when it grows.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chatId]);

  const shown = pending && !(pending.savedIn && turns.length > pending.before) ? pending : null;
  const busy = shown !== null;
  const writing = useDeferredValue(shown?.answer ?? "");

  async function ask() {
    const question = text.trim();
    if (busy || left === 0 || question.length < 2) return;
    const controller = new AbortController();
    reading.current = controller;
    setProblem(null);
    setText("");
    setPending({ question, answer: "", before: turns.length, savedIn: null });
    requestAnimationFrame(() => newest.current?.scrollIntoView({ block: "start" }));
    const result = await sendMessage(
      { chat_id: chatId, text: question },
      (piece) => {
        if (controller.signal.aborted) return;
        setPending((now) => now && { ...now, answer: now.answer + piece });
      },
      controller.signal,
    );
    if (controller.signal.aborted) return;
    if (result.ok) {
      setPending((now) => now && { ...now, savedIn: result.chatId });
      if (!chatId) router.replace(`/chat?id=${result.chatId}`, { scroll: false });
    } else {
      setPending(null);
      setText(question);
      setProblem(result.message);
    }
    router.refresh();
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void ask();
  }

  // On a computer, Enter sends and Shift+Enter starts a new line. On a phone, Enter is a new line.
  function pressKey(event: KeyboardEvent) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    if (!window.matchMedia("(pointer: fine)").matches) return;
    event.preventDefault();
    void ask();
  }

  return (
    <>
      <ol aria-label="Messages" className="space-y-10">
        {turns.map((turn, index) => (
          <li key={turn.id} ref={!shown && index === turns.length - 1 ? newest : undefined} className="scroll-mt-4">
            <Question>{turn.question}</Question>
            <Answer practice={turn.practice} facts={turn.facts} finished={turn.finished}>
              {turn.answer}
            </Answer>
          </li>
        ))}
        {shown && (
          <li ref={newest} className="scroll-mt-4">
            <Question>{shown.question}</Question>
            {writing ? <Answer practice={practice}>{writing}</Answer> : <p className="mt-5 text-lg">Thinking</p>}
          </li>
        )}
      </ol>
      <p role="status" className="sr-only">
        {busy ? "The answer is being written." : pending && "The answer is ready."}
      </p>

      {turns.length === 0 && !busy && (
        <div role="group" aria-label="Ideas for a question" className="grid gap-3 sm:grid-cols-2">
          {ideas.map((idea) => (
            <button
              key={idea}
              type="button"
              onClick={() => setText(idea)}
              className="min-h-14 rounded-2xl bg-mist px-5 py-3 text-left text-lg hover:bg-ocean hover:text-white"
            >
              {idea}
            </button>
          ))}
        </div>
      )}

      <div className="sticky bottom-0 mt-10 bg-white pt-2 pb-4">
        <Notice>{problem}</Notice>
        <form onSubmit={submit} className="mt-2 rounded-3xl border-2 border-slate bg-white p-3 focus-within:border-ocean">
          <label htmlFor={id} className="sr-only">
            Your message
          </label>
          <textarea
            id={id}
            aria-describedby={`${id}-hint`}
            value={text}
            onChange={(event) => setText(event.target.value)}
            onKeyDown={pressKey}
            placeholder="Ask about any subject or your roadmap"
            maxLength={LONGEST}
            rows={1}
            className="field-sizing-content max-h-48 min-h-12 w-full resize-none rounded-2xl px-3 py-2 text-lg placeholder:text-evergreen/70"
          />
          <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 pl-3">
            <p>{left === 0 ? "No messages left. Try tomorrow." : `${left} of ${aDay} messages left today`}</p>
            <Button type="submit" disabled={busy || left === 0 || text.trim().length < 2}>
              {busy ? "Writing" : "Send"}
            </Button>
          </div>
        </form>
        <p id={`${id}-hint`} className="mt-2 text-center text-evergreen/80">
          AI can be wrong, so check what matters. Don’t type private details.
        </p>
      </div>
    </>
  );
}

function Question({ children }: { children: string }) {
  return (
    <h2 className="ml-auto w-fit max-w-[85%] rounded-3xl rounded-br-md bg-mist px-5 py-3 text-lg break-words whitespace-pre-line">
      <span className="sr-only">You asked: </span>
      {children}
    </h2>
  );
}

type AnswerProps = { children: string; practice: boolean; finished?: boolean; facts?: ChatTurn["facts"] };

function Answer({ children, practice, finished = true, facts = [] }: AnswerProps) {
  return (
    <div className="mt-5">
      <p className="mb-2 text-evergreen/75">{practice ? "Practice answer, not from an AI" : "Written by AI, not checked"}</p>
      <AnswerText>{children}</AnswerText>
      {!finished && <p className="mt-4 text-lg font-semibold">This answer was too long to finish. Ask for the next part.</p>}
      {facts.length > 0 && (
        <div className="mt-5 border-l-2 border-ocean pl-5">
          <h3 className="text-lg font-semibold">Checked facts</h3>
          {facts.map((fact) => (
            <div key={`${fact.career}/${fact.key}`} className="mt-3">
              <p className="text-lg">
                <strong>{fact.career}:</strong> {fact.heading}. {fact.detail}
              </p>
              <SourceLink fact={fact} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
