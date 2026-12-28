"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  useDeferredValue,
  useEffect,
  useId,
  useRef,
  useState,
  type ClipboardEvent,
  type FormEvent,
  type KeyboardEvent,
  type ReactNode,
} from "react";
import { Notice } from "@/components/ui/notice";
import { post } from "@/lib/api";
import { SourceLink } from "@/features/careers/sources";
import { useReady } from "@/lib/use-ready";
import { AnswerText } from "./answer-text";
import { PHOTO_QUESTION, WAYS, type ChatTurn, type PagesToSend, type ShownPages, type Way } from "./chat";
import { CopyButton } from "./copy-button";
import { Icon } from "./icon";
import { PdfPages, type PdfToAsk } from "./pdf-pages";
import { PhotoButton, PhotosToSend, usePhotos } from "./photos";
import { RateAnswer } from "./rate-answer";
import { sendMessage } from "./send-message";

const LONGEST = 4000;

type Props = {
  chatId: string | null;
  turns: ChatTurn[];
  start: string;
  ideas: string[];
  practice: boolean;
  /** The way of explaining chosen last. */
  lastWay?: Way | null;
  /** A PDF that this new chat is about. */
  pdf?: PdfToAsk | null;
  /** Who gets the photos, and whether the student has agreed to that. */
  company?: string;
  agreedToPhotos?: boolean;
};

/** A message on its way. It stays on the page until the saved copy has arrived. */
type Pending = {
  question: string;
  answer: string;
  /** The messages that were saved when this one was sent. */
  before: ChatTurn[];
  savedIn: string | null;
  /** The answer that this one replaces. */
  again?: string;
  pdf: ShownPages | null;
  photos: string[];
};

export function Conversation({
  chatId,
  turns,
  start,
  ideas,
  practice,
  lastWay = null,
  pdf = null,
  company = "",
  agreedToPhotos = false,
}: Props) {
  const id = useId();
  const router = useRouter();
  const ready = useReady();
  const [text, setText] = useState(start);
  const [way, setWay] = useState(lastWay);
  const [pending, setPending] = useState<Pending | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [place, setPlace] = useState({ chatId, start });
  const [pages, setPages] = useState<PagesToSend | null>(null);
  const { photos, clear: clearPhotos, ...photo } = usePhotos();
  const [photosAllowed, setPhotosAllowed] = useState(agreedToPhotos);
  const [stopping, setStopping] = useState(false);
  const answerId = useRef<string | null>(null);
  const wantsToStop = useRef(false);
  const reading = useRef<AbortController | null>(null);
  const readingIn = useRef(chatId);
  const leaving = useRef<ReturnType<typeof setTimeout>>(undefined);
  const list = useRef<HTMLDivElement>(null);
  const following = useRef(true);
  const box = useRef<HTMLTextAreaElement>(null);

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
  // React can also hide it for only a moment, which must not lose a message. So wait before stopping.
  useEffect(() => {
    clearTimeout(leaving.current);
    if (readingIn.current !== chatId) {
      readingIn.current = chatId;
      reading.current?.abort();
      clearPhotos();
    }
    return () => {
      leaving.current = setTimeout(() => {
        reading.current?.abort();
        setPending(null);
      });
    };
  }, [chatId, clearPhotos]);

  // A replaced answer does not make the list longer, but the saved copy is always a new list.
  const arrived = pending?.savedIn && (pending.again ? turns !== pending.before : turns.length > pending.before.length);
  const shown = pending && !arrived ? pending : null;
  const saved = shown?.again ? turns.filter(({ id }) => id !== shown.again) : turns;
  const busy = shown !== null;
  const waitingForPages = pdf !== null && pages === null;
  const empty = turns.length === 0 && !busy;
  const withPhotos = !pdf && (photos.length > 0 || photo.preparing);
  const waitingForPhotos = withPhotos && (photo.preparing || !photosAllowed);
  const waiting = waitingForPages || waitingForPhotos;
  const writing = useDeferredValue(shown?.answer ?? "");

  // Keep the newest words in sight, unless the student has scrolled up to read.
  useEffect(() => {
    following.current = true;
  }, [chatId]);
  useEffect(() => {
    if (list.current && following.current) list.current.scrollTop = list.current.scrollHeight;
  }, [chatId, turns.length, busy, writing]);

  function noticeScroll() {
    const { scrollHeight, scrollTop, clientHeight } = list.current!;
    following.current = scrollHeight - scrollTop - clientHeight < 80;
  }

  function focusBox() {
    // On a phone the keyboard would cover the answer.
    if (window.matchMedia("(pointer: fine)").matches) box.current?.focus();
  }

  function stop() {
    wantsToStop.current = true;
    setStopping(true);
    focusBox();
    if (answerId.current) void post("/chats/stop", { answer_id: answerId.current });
  }

  async function ask(message: string, again?: string) {
    const question = message.trim() || (photos.length > 0 ? PHOTO_QUESTION : "");
    if (busy || (waiting && !again) || question.length < 2) return;
    const sending = again ? [] : photos;
    const controller = new AbortController();
    reading.current = controller;
    setProblem(null);
    setStopping(false);
    answerId.current = null;
    wantsToStop.current = false;
    if (!again) setText("");
    setPending({
      question,
      answer: "",
      before: turns,
      savedIn: null,
      again,
      pdf: pages && numbersOnly(pages),
      photos: sending,
    });
    following.current = true;
    // The pressed button changes, so the keyboard needs a new place.
    focusBox();
    const result = await sendMessage(
      { chat_id: chatId, text: question, way, again, pdf: pages, photos: sending },
      (piece) => {
        if (controller.signal.aborted) return;
        setPending((now) => now && { ...now, answer: now.answer + piece });
      },
      controller.signal,
      (id) => {
        answerId.current = id;
        if (wantsToStop.current) stop();
      },
    );
    if (controller.signal.aborted) return;
    if (result.ok && result.chatId) {
      setPending((now) => now && { ...now, savedIn: result.chatId });
      if (!again) clearPhotos();
      if (!chatId) router.replace(`/chat?id=${result.chatId}`, { scroll: false });
    } else {
      // Nothing was saved. Give the question back, unless the first answer is still there.
      setPending(null);
      if (!again) setText(message);
      setProblem(result.ok ? null : result.message);
    }
    router.refresh();
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void ask(text);
  }

  /** A copied picture, such as a screenshot, can be pasted into the message. */
  function paste(event: ClipboardEvent) {
    const files = [...event.clipboardData.files].filter(({ type }) => type.startsWith("image/"));
    if (pdf || !files.length) return;
    event.preventDefault();
    void photo.add(files);
  }

  // On a computer, Enter sends and Shift+Enter starts a new line. On a phone, Enter is a new line.
  function pressKey(event: KeyboardEvent) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    if (!window.matchMedia("(pointer: fine)").matches) return;
    event.preventDefault();
    void ask(text);
  }

  // An empty chat keeps everything together in the middle. The message box stays the same one, so typing is never lost.
  return (
    <div
      className={`flex min-h-0 flex-1 flex-col ${empty ? "overflow-y-auto pb-[12vh] before:flex-1 after:flex-1" : ""}`}
    >
      <div
        ref={list}
        onScroll={noticeScroll}
        role="region"
        aria-label="Conversation"
        tabIndex={empty ? undefined : 0}
        className={empty ? "shrink-0" : "min-h-0 flex-1 overflow-y-auto -outline-offset-4"}
      >
        <div className="mx-auto max-w-3xl px-4 py-6 sm:px-6">
          {empty ? (
            <div className="text-center">
              <h1 className="type-display text-4xl sm:text-5xl">What do you want to learn?</h1>
              {practice && (
                <p className="mx-auto mt-4 max-w-xl text-lg">
                  <strong>Practice mode.</strong> The real AI is not connected yet, so answers are samples. Nothing you
                  type leaves VIDYORA.
                </p>
              )}
            </div>
          ) : (
            !chatId && <h1 className="sr-only">New chat</h1>
          )}
          <ol aria-label="Messages" className="space-y-10 empty:hidden">
            {saved.map((turn) => (
              <li key={turn.id}>
                <Question pdf={turn.pdf} photos={savedPhotos(turn)}>
                  {turn.question}
                </Question>
                <Answer
                  practice={turn.practice}
                  facts={turn.facts}
                  finished={turn.finished}
                  stopped={turn.stopped}
                  buttons={
                    <>
                      {turn === turns.at(-1) && !busy && (
                        <button
                          type="button"
                          onClick={() => void ask(turn.question, turn.id)}
                          className="min-h-11 rounded-lg px-3 font-semibold text-ocean hover:bg-mist"
                        >
                          Try again
                        </button>
                      )}
                      <RateAnswer key={turn.answer} id={turn.id} saved={turn.helpful} />
                    </>
                  }
                >
                  {turn.answer}
                </Answer>
              </li>
            ))}
            {shown && (
              <li>
                {shown.again ? (
                  <Question pdf={turns.at(-1)?.pdf} photos={savedPhotos(turns.at(-1))}>
                    {shown.question}
                  </Question>
                ) : (
                  <Question pdf={shown.pdf} photos={shown.photos}>
                    {shown.question}
                  </Question>
                )}
                {writing ? (
                  <Answer practice={practice} writing>
                    {writing}
                  </Answer>
                ) : (
                  <Typing />
                )}
              </li>
            )}
          </ol>
        </div>
      </div>
      <p role="status" className="sr-only">
        {busy ? "The answer is being written." : pending && "The answer is ready."}
      </p>

      <div className="mx-auto w-full max-w-3xl shrink-0 px-4 pb-3 sm:px-6">
        {pdf && (
          <div hidden={!empty}>
            <PdfPages key={pdf.id} pdf={pdf} practice={practice} onReady={setPages} />
          </div>
        )}
        {withPhotos && !busy && (
          <PhotosToSend
            photos={photos}
            preparing={photo.preparing}
            practice={practice}
            company={company}
            agreed={photosAllowed}
            onAgree={() => setPhotosAllowed(true)}
            onRemove={photo.remove}
          />
        )}
        <Notice>{problem ?? photo.problem}</Notice>
        <form
          onSubmit={submit}
          className="mt-2 flex items-end gap-2 rounded-3xl border-2 border-slate/60 bg-white p-2 shadow-[0_6px_24px] shadow-evergreen/10 has-[textarea:focus]:border-ocean has-[textarea:focus]:ring-2 has-[textarea:focus]:ring-bright"
        >
          {!pdf && (
            <PhotoButton disabled={!ready || busy || photo.preparing} onChoose={(files) => void photo.add(files)} />
          )}
          <label htmlFor={id} className="sr-only">
            Your message
          </label>
          <textarea
            ref={box}
            id={id}
            aria-describedby={`${id}-hint`}
            value={text}
            onChange={(event) => setText(event.target.value)}
            onKeyDown={pressKey}
            onPaste={paste}
            placeholder={pdf && empty ? "Ask about these pages" : "Ask anything"}
            maxLength={LONGEST}
            rows={1}
            className="field-sizing-content max-h-52 min-h-12 min-w-0 flex-1 resize-none rounded-2xl px-3 py-2.5 text-lg outline-none! placeholder:text-evergreen/70"
          />
          <button
            type={busy ? "button" : "submit"}
            disabled={busy ? stopping : waiting || (text.trim().length < 2 && !(photos.length && !text.trim()))}
            // The second click of a double click on Send must not stop the answer.
            onClick={(event) => busy && event.detail < 2 && stop()}
            // Nor may it mark the text on the page.
            onMouseDown={(event) => event.detail > 1 && event.preventDefault()}
            aria-label={busy ? "Stop" : "Send"}
            title={busy ? "Stop" : "Send"}
            className="grid size-12 shrink-0 place-items-center rounded-2xl bg-ocean text-white hover:bg-slate disabled:bg-slate/60"
          >
            <Icon name={busy ? "stop" : "send"} />
          </button>
        </form>
        <p className="mt-2 flex flex-wrap items-center justify-center gap-x-2 text-lg">
          <label htmlFor={`${id}-way`}>Explain it</label>
          <select
            id={`${id}-way`}
            value={way ?? ""}
            disabled={!ready}
            onChange={({ target }) => setWay((target.value || null) as Way | null)}
            className="min-h-11 rounded-lg border-2 border-slate/60 bg-white px-2 font-semibold"
          >
            {WAYS.map(([value, name]) => (
              <option key={value} value={value}>
                {name}
              </option>
            ))}
          </select>
        </p>
        <p id={`${id}-hint`} className="mt-2 text-center text-evergreen/80">
          AI can be wrong. Don’t type private details. Feeling unsafe? Call{" "}
          <a href="tel:14416" className="font-semibold underline underline-offset-4">
            14416
          </a>{" "}
          in India.
        </p>
      </div>

      {empty && (
        <div
          role="group"
          aria-label="Ideas for a question"
          className="mx-auto flex w-full max-w-3xl shrink-0 flex-wrap justify-center gap-2 px-4 pt-3 pb-4 sm:px-6"
        >
          {ideas.map((idea) => (
            <button
              key={idea}
              type="button"
              onClick={() => void ask(idea)}
              disabled={waiting}
              className="min-h-11 rounded-2xl border-2 border-evergreen/25 px-4 py-1.5 text-left text-lg enabled:hover:border-ocean enabled:hover:bg-mist disabled:opacity-60"
            >
              {idea}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

const numbersOnly = ({ pdf_id, title, pages }: PagesToSend): ShownPages => ({
  pdf_id,
  title,
  pages: pages.map(({ page }) => page),
});

const savedPhotos = (turn?: ChatTurn) => turn?.photos.map((number) => `/api/chats/turns/${turn.id}/photos/${number}`);

type QuestionProps = { children: string; pdf?: ShownPages | null; photos?: string[] };

function Question({ children, pdf, photos = [] }: QuestionProps) {
  return (
    <>
      <h2 className="ml-auto w-fit max-w-[85%] rounded-2xl bg-mist px-5 py-3 text-lg break-words whitespace-pre-line">
        <span className="sr-only">You asked: </span>
        {children}
      </h2>
      {photos.length > 0 && (
        <ul aria-label="Your photos" className="mt-2 flex flex-wrap justify-end gap-2">
          {photos.map((photo, index) => (
            <li key={index}>
              {/* eslint-disable-next-line @next/next/no-img-element -- private, so it must not pass through the picture service */}
              <img
                src={photo}
                alt={`Photo ${index + 1}`}
                className="h-44 max-w-full rounded-xl border-2 border-evergreen/20 bg-white object-contain"
              />
            </li>
          ))}
        </ul>
      )}
      {pdf && (
        <p className="mt-2 ml-auto w-fit max-w-[85%] break-words">
          With {pdf.pages.length === 1 ? "page" : "pages"} {pdf.pages.join(", ")} of{" "}
          <Link href={`/learn/pdfs/${pdf.pdf_id}`} className="underline underline-offset-4">
            {pdf.title}
          </Link>
        </p>
      )}
    </>
  );
}

function Typing() {
  return (
    <div className="mt-6 flex items-center gap-3">
      <span aria-hidden className="flex gap-1.5">
        {[0, 200, 400].map((delay) => (
          <span
            key={delay}
            style={{ animationDelay: `${delay}ms` }}
            className="size-2.5 rounded-full bg-ocean motion-safe:animate-pulse"
          />
        ))}
      </span>
      <p className="text-lg text-evergreen/75">Thinking</p>
    </div>
  );
}

type AnswerProps = {
  children: string;
  practice: boolean;
  writing?: boolean;
  finished?: boolean;
  stopped?: boolean;
  buttons?: ReactNode;
  facts?: ChatTurn["facts"];
};

function Answer({ children, practice, writing = false, finished = true, stopped, buttons, facts = [] }: AnswerProps) {
  return (
    <div className="mt-6">
      <AnswerText>{children}</AnswerText>
      {!finished && (
        <p className="mt-4 text-lg font-semibold">This answer was too long to finish. Ask for the next part.</p>
      )}
      {stopped && <p className="mt-4 text-lg font-semibold">You stopped this answer.</p>}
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
      <div className="mt-3 flex flex-wrap items-center gap-x-3">
        {!writing && <CopyButton text={children} />}
        {buttons}
        <p className="text-evergreen/75">
          {practice ? "Practice answer, not from an AI" : "Written by AI, not checked"}
        </p>
      </div>
    </div>
  );
}
