import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { buttonStyle } from "@/components/ui/button";
import { IDEAS, type Chat, type ChatHome } from "@/features/chat/chat";
import { Conversation } from "@/features/chat/conversation";
import { DeleteChat } from "@/features/chat/delete-chat";
import { Panel } from "@/features/chat/panel";
import { TurnOff, TurnOn } from "@/features/chat/permission-buttons";
import { countryName } from "@/features/onboarding/countries";
import type { Roadmap } from "@/features/roadmap/roadmap";
import { readPrivate } from "@/lib/backend";

export const metadata: Metadata = { title: "Ask AI | VIDYORA" };

type Search = Promise<{ id?: string | string[]; step?: string | string[] }>;

export default function ChatPage({ searchParams }: { searchParams: Search }) {
  return (
    <Suspense fallback={<p className="p-6 text-lg text-evergreen/75">Opening your chats</p>}>
      <YourChats searchParams={searchParams} />
    </Suspense>
  );
}

async function YourChats({ searchParams }: { searchParams: Search }) {
  const { id, step } = await searchParams;
  const [home, roadmap, chat] = await Promise.all([
    readPrivate<ChatHome>("/chats"),
    readPrivate<Roadmap>("/roadmap"),
    typeof id === "string" ? readPrivate<Chat>(`/chats/${encodeURIComponent(id)}`) : null,
  ]);
  if (!home.available || !home.agreed) return <BeforeYouStart home={home} />;

  const asked = roadmap.steps.find(({ key }) => key === step);
  const next = roadmap.steps.find(({ key }) => key === roadmap.next_key);
  const chats = <YourList chats={home.chats} open={chat?.id} />;
  return (
    <div className="flex h-full">
      <aside aria-label="Your chats" className="w-72 shrink-0 overflow-y-auto bg-mist p-4 max-lg:hidden">
        {chats}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex shrink-0 items-center gap-3 px-4 py-2 sm:px-6">
          <Panel id="chat-list" name="Chats" side className="lg:hidden">
            {chats}
          </Panel>
          <h1 className="min-w-0 flex-1 truncate text-lg font-semibold">{chat ? chat.title : "New chat"}</h1>
          <Panel key={chat?.id} id="chat-settings" name="Settings">
            {chat && <DeleteChat id={chat.id} />}
            <Details home={home} />
            <Help />
            <div className="mt-8">
              <TurnOff />
            </div>
          </Panel>
        </div>
        <Conversation
          chatId={chat?.id ?? null}
          turns={chat?.turns ?? []}
          start={asked ? `Explain this step to me in simple words: ${asked.heading}` : ""}
          ideas={[IDEAS[0], next ? "Explain my next step in simple words" : "Help me choose between two careers", ...IDEAS.slice(1)]}
          left={home.left_today}
          aDay={home.messages_a_day}
          practice={home.practice}
        />
      </div>
    </div>
  );
}

function BeforeYouStart({ home }: { home: ChatHome }) {
  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl px-5 py-10">
        <h1 className="type-display text-4xl sm:text-5xl">Ask AI</h1>
        <p className="mt-4 text-lg text-evergreen/85">
          Ask about any school or college subject, your study plan or your roadmap. The AI is not a person, and it can
          be wrong. The facts with an official source are the ones to trust.
        </p>
        {home.practice && <PracticeNote />}
        {home.available ? (
          <section aria-labelledby="before" className="mt-8 rounded-lg bg-mist p-6">
            <h2 id="before" className="text-2xl font-semibold">
              Before you start
            </h2>
            <ul className="mt-3 list-disc space-y-2 pl-6 text-lg">
              <li>
                With the real AI, each message goes to {home.company}, the company that runs it, together with the chat
                so far and the details below.
              </li>
              <li>We never add your name, email, age, city or school from your account.</li>
              <li>{home.company} does not normally train its AI on this, and normally deletes it within 30 days.</li>
              <li>VIDYORA keeps your chats until you delete them, turn this off or delete your account.</li>
            </ul>
            <TurnOn />
          </section>
        ) : (
          <p className="mt-8 text-xl font-semibold">The AI is not available right now. Your roadmap still works.</p>
        )}
        {home.available && <Details home={home} />}
        <Help />
        {home.agreed && (
          <div className="mt-10">
            <TurnOff />
          </div>
        )}
      </div>
    </div>
  );
}

function PracticeNote() {
  return (
    <p className="mt-6 rounded-lg border-2 border-dashed border-evergreen/75 p-4 text-lg">
      <strong>Practice mode.</strong> The real AI is not connected yet. Answers are samples, and nothing you type leaves
      VIDYORA.
    </p>
  );
}

function YourList({ chats, open }: { chats: ChatHome["chats"]; open?: string }) {
  return (
    <>
      <Link href="/chat" className={`${buttonStyle("quiet")} w-full bg-white`}>
        New chat
      </Link>
      {chats.length > 0 && (
        <>
          <h2 className="mt-6 px-3 font-semibold">Your chats</h2>
          <ul className="mt-1">
            {chats.map(({ id, title }) => (
              <li key={id}>
                <Link
                  href={`/chat?id=${id}`}
                  aria-current={id === open ? "page" : undefined}
                  className="block truncate rounded-lg px-3 py-2.5 text-lg hover:underline aria-[current]:bg-ocean aria-[current]:font-semibold aria-[current]:text-white"
                >
                  {title}
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

function Details({ home }: { home: ChatHome }) {
  return (
    <details className="mt-8 rounded-lg bg-mist p-6 text-lg">
      <summary className="cursor-pointer text-xl font-semibold">What the AI is told about you</summary>
      <dl className="mt-4 space-y-3">
        {home.about_you.map(({ label, value }) => (
          <div key={label}>
            <dt className="font-semibold">{label}</dt>
            <dd className="break-words">{label === "Country" ? countryName(value) : value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4">
        This comes from your roadmap and{" "}
        <Link href="/profile" className="underline underline-offset-4">
          your profile
        </Link>
        , where you can change or remove it.
      </p>
    </details>
  );
}

function Help() {
  return (
    <aside aria-labelledby="help" className="mt-10 text-lg">
      <h2 id="help" className="text-xl font-semibold">
        Feeling very low or unsafe?
      </h2>
      <p className="mt-1">
        Please talk to someone you trust now. In India, call{" "}
        <a href="tel:14416" className="font-semibold underline underline-offset-4">
          Tele MANAS on 14416
        </a>
        , the government’s free helpline, at any hour. In danger, call{" "}
        <a href="tel:112" className="font-semibold underline underline-offset-4">
          112
        </a>
        . In another country, call your local emergency number.
      </p>
    </aside>
  );
}
