"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Button, buttonStyle } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { read } from "@/lib/api";
import { IDEAS, type Chat, type ChatHome } from "./chat";
import { Conversation } from "./conversation";

type Loaded = { home: ChatHome; chat: Chat | null };

/** The round button on every student page. It opens a small chat, which stays open from page to page. */
export function ChatIcon() {
  const [open, setOpen] = useState(false);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const icon = useRef<HTMLButtonElement>(null);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    box.current?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setOpen(false);
      icon.current?.focus();
    };
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [open]);

  async function load(chatId: string | null) {
    setProblem(null);
    const [home, chat] = await Promise.all([
      read<ChatHome>("/chats"),
      chatId ? read<Chat>(`/chats/${chatId}`) : { ok: true as const, found: null },
    ]);
    if (!home.ok) return setProblem(home.message);
    // The chat may have been deleted on the Ask AI page.
    setLoaded({ home: home.found, chat: chat.ok ? chat.found : null });
  }

  function show() {
    setOpen(true);
    void load(loaded?.chat?.id ?? null);
  }

  function close() {
    setOpen(false);
    icon.current?.focus();
  }

  const chat = loaded?.chat ?? null;
  return (
    <>
      <button
        ref={icon}
        type="button"
        onClick={open ? close : show}
        aria-expanded={open}
        aria-label={open ? "Close the AI chat" : "Open the AI chat"}
        className="fixed right-4 bottom-4 z-30 grid size-16 place-items-center rounded-full bg-ocean text-white shadow-lg ring-4 ring-white hover:bg-teal-dark sm:right-6 sm:bottom-6"
      >
        <svg
          viewBox="0 0 32 32"
          aria-hidden="true"
          className="size-8"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          {open ? (
            <path d="M8 8l16 16M24 8L8 24" />
          ) : (
            <path d="M8 5h16a4 4 0 0 1 4 4v10a4 4 0 0 1-4 4h-9l-7 5v-5a4 4 0 0 1-4-4V9a4 4 0 0 1 4-4zM11 14h.01M16 14h.01M21 14h.01" />
          )}
        </svg>
      </button>

      <div
        ref={box}
        hidden={!open}
        role="dialog"
        aria-label="AI chat"
        tabIndex={-1}
        className="fixed inset-0 z-40 flex flex-col overflow-hidden bg-white outline-none [&[hidden]]:hidden sm:inset-auto sm:right-6 sm:bottom-26 sm:h-[min(40rem,calc(100dvh-8rem))] sm:w-[26rem] sm:rounded-2xl sm:border-2 sm:border-ocean sm:shadow-xl"
      >
        <div className="flex shrink-0 items-center gap-4 bg-ocean px-4 py-2 text-lg text-white">
          <p className="flex-1 font-semibold">VIDYORA AI</p>
          {chat && (
            <HeaderButton onClick={() => setLoaded((now) => now && { ...now, chat: null })}>New chat</HeaderButton>
          )}
          <Link
            href={chat ? `/chat?id=${chat.id}` : "/chat"}
            className="py-2 underline underline-offset-4 focus-visible:outline-white"
          >
            Full screen
          </Link>
          <HeaderButton onClick={close}>Close</HeaderButton>
        </div>
        {problem ? (
          <div className="space-y-4 p-5">
            <Notice>{problem}</Notice>
            <Button onClick={() => void load(chat?.id ?? null)}>Try again</Button>
          </div>
        ) : !loaded ? (
          <p className="p-5 text-lg text-evergreen/75">Opening the chat</p>
        ) : !loaded.home.available ? (
          <p className="p-5 text-lg">The AI is not available right now. Your roadmap still works.</p>
        ) : !loaded.home.agreed ? (
          <div className="space-y-5 p-5 text-lg">
            <p>Hi! I can help with any subject, your roadmap or your study plan.</p>
            <p>First, see what happens to your messages and turn me on. You only do this once.</p>
            <Link href="/chat" className={buttonStyle()}>
              Turn on the AI
            </Link>
          </div>
        ) : (
          <Conversation
            chatId={chat?.id ?? null}
            turns={chat?.turns ?? []}
            start=""
            ideas={IDEAS}
            left={loaded.home.left_today}
            aDay={loaded.home.messages_a_day}
            practice={loaded.home.practice}
            onChange={(id) => void load(id)}
          />
        )}
      </div>
    </>
  );
}

function HeaderButton({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" onClick={onClick} className="py-2 underline underline-offset-4 focus-visible:outline-white">
      {children}
    </button>
  );
}
