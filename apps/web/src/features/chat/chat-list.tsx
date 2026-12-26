"use client";

import Link from "next/link";
import { useId, useState } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { MainMenu } from "@/components/student/main-menu";
import type { ChatHome } from "./chat";
import { Icon } from "./icon";

type Props = { chats: ChatHome["chats"]; open?: string };

/** The left side on a computer. It can fold away to leave more room for the chat. */
export function ChatSide({ chats, open }: Props) {
  const [folded, setFolded] = useState(false);
  return (
    <aside
      aria-label="Your chats"
      className={`flex shrink-0 flex-col bg-mist max-lg:hidden ${folded ? "w-18 items-center py-4" : "w-76 p-4"}`}
    >
      <div className="mb-5 flex items-center justify-between gap-3">
        {!folded && (
          <Link href="/dashboard" aria-label="VIDYORA dashboard" className="px-3">
            <BrandLogo />
          </Link>
        )}
        <button
          type="button"
          onClick={() => setFolded(!folded)}
          aria-expanded={!folded}
          aria-label="Chat list"
          title={folded ? "Show the chat list" : "Hide the chat list"}
          className="grid size-11 place-items-center rounded-lg hover:bg-ocean/15"
        >
          <Icon name="side" />
        </button>
      </div>
      {folded ? (
        <Link
          href="/chat"
          aria-label="New chat"
          title="New chat"
          className="grid size-11 place-items-center rounded-full bg-ocean text-white hover:bg-slate"
        >
          <Icon name="add" />
        </Link>
      ) : (
        <ChatList chats={chats} open={open} />
      )}
    </aside>
  );
}

/** Starts, finds and opens chats, and leads back to the rest of VIDYORA. */
export function ChatList({ chats, open }: Props) {
  const id = useId();
  const [search, setSearch] = useState("");
  const wanted = search.trim().toLowerCase();
  const found = chats.filter(({ title }) => title.toLowerCase().includes(wanted));
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <Link
        href="/chat"
        className="flex min-h-12 shrink-0 items-center gap-3 rounded-lg px-3 text-lg font-semibold text-ocean hover:bg-white"
      >
        <Icon name="add" />
        New chat
      </Link>
      {chats.length > 0 && (
        <>
          <label htmlFor={id} className="sr-only">
            Find a chat
          </label>
          <input
            id={id}
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Find a chat"
            className="mt-3 min-h-11 w-full shrink-0 rounded-lg border-2 border-slate/60 bg-white px-3 text-lg placeholder:text-evergreen/70"
          />
          <h2 className="mt-5 px-3 font-semibold">Your chats</h2>
          <p role="status" className="px-3 text-lg empty:hidden">
            {found.length === 0 && "No chat has this name."}
          </p>
          <ul className="mt-1 min-h-0 flex-1 overflow-y-auto">
            {found.map(({ id: chat, title }) => (
              <li key={chat}>
                <Link
                  href={`/chat?id=${chat}`}
                  aria-current={chat === open ? "page" : undefined}
                  className="block truncate rounded-lg px-3 py-2 text-lg -outline-offset-3 hover:bg-ocean/15 aria-[current]:bg-white aria-[current]:font-semibold"
                >
                  {title}
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
      <MainMenu className="mt-auto grid shrink-0 grid-cols-2 gap-x-3 border-t-2 border-evergreen/10 px-3 pt-3 text-lg" />
    </div>
  );
}
