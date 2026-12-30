import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { PageBackdrop } from "@/components/student/page-backdrop";
import { StudentFrame } from "@/components/student/student-frame";
import { IDEAS, PAGE_IDEAS, type Chat, type ChatHome } from "@/features/chat/chat";
import { ChatList, ChatSide } from "@/features/chat/chat-list";
import { ChatSettings } from "@/features/chat/chat-settings";
import { Conversation } from "@/features/chat/conversation";
import { DeleteChat } from "@/features/chat/delete-chat";
import { Help } from "@/features/chat/help";
import { Panel } from "@/features/chat/panel";
import { TurnOff, TurnOn } from "@/features/chat/permission-buttons";
import { countryName } from "@/features/onboarding/countries";
import { nearestPage, type Pdf } from "@/features/pdfs/pdf";
import type { Roadmap } from "@/features/roadmap/roadmap";
import { readPrivate } from "@/lib/backend";

type Search = Promise<Partial<Record<"id" | "step" | "pdf" | "page", string | string[]>>>;

// Read for the title and again for the page. Next.js asks the backend only once.
const readChat = (id: string) => readPrivate<Chat>(`/chats/${encodeURIComponent(id)}`);

export async function generateMetadata({ searchParams }: { searchParams: Search }): Promise<Metadata> {
  const { id } = await searchParams;
  return { title: `${typeof id === "string" ? (await readChat(id)).title : "Chat"} | VIDYORA` };
}

export default function ChatPage({ searchParams }: { searchParams: Search }) {
  return (
    <Suspense fallback={<p className="p-6 text-lg text-evergreen/75">Opening your chats</p>}>
      <YourChats searchParams={searchParams} />
    </Suspense>
  );
}

async function YourChats({ searchParams }: { searchParams: Search }) {
  const { id, step, pdf: pdfId, page } = await searchParams;
  const [home, roadmap, chat, pdf] = await Promise.all([
    readPrivate<ChatHome>("/chats"),
    readPrivate<Roadmap>("/roadmap"),
    typeof id === "string" ? readChat(id) : null,
    typeof pdfId === "string" && !id ? readPrivate<Pdf>(`/pdfs/${encodeURIComponent(pdfId)}`) : null,
  ]);
  if (!home.available || !home.agreed) return <BeforeYouStart home={home} />;

  const asked = roadmap.steps.find(({ key }) => key === step);
  const next = roadmap.steps.find(({ key }) => key === roadmap.next_key);
  return (
    <div className="isolate flex min-h-0 flex-1 lg:gap-4 lg:p-4">
      {/* Phones have no white panel around the words, so they stay on plain white. */}
      <PageBackdrop className="max-lg:hidden" />
      <ChatSide chats={home.chats} open={chat?.id} />

      <div className="flex min-w-0 flex-1 flex-col overflow-clip lg:panel">
        <div className="flex shrink-0 items-center gap-3 px-4 py-2 sm:px-6">
          <Panel id="chat-list" name="Chats" side className="lg:hidden">
            <ChatList chats={home.chats} open={chat?.id} />
          </Panel>
          <div className="min-w-0 flex-1">
            {chat && <h1 className="truncate text-lg font-semibold">{chat.title}</h1>}
          </div>
          <Panel key={chat?.id} id="chat-settings" name="Settings">
            {chat && <DeleteChat id={chat.id} />}
            <ChatSettings settings={home.settings} company={home.company} />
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
          ideas={
            pdf
              ? PAGE_IDEAS
              : [
                  IDEAS[0],
                  next ? "Explain my next step in simple words" : "Help me choose between two careers",
                  ...IDEAS.slice(1),
                ]
          }
          pdf={
            pdf && {
              id: pdf.id,
              title: pdf.title,
              page: nearestPage(String(page), pdf.pages ?? 1) ?? pdf.page,
              company: home.company,
              agreed: home.agreed_to_pdf_pages,
            }
          }
          practice={home.practice}
          lastWay={home.settings.way}
          company={home.company}
          agreedToPhotos={home.agreed_to_photos}
        />
      </div>
    </div>
  );
}

function BeforeYouStart({ home }: { home: ChatHome }) {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <StudentFrame>
        <div className="max-w-4xl">
          <h1 className="type-display text-3xl sm:text-4xl">Chat</h1>
          <p className="mt-4 text-lg text-evergreen/85">
            Ask about any school or college subject, your study plan or your roadmap. The AI is not a person, and it can
            be wrong. The facts with an official source are the ones to trust.
          </p>
          {home.practice && <PracticeNote />}
          {home.available ? (
            <section aria-labelledby="before" className="panel mt-6 p-5 sm:p-7">
              <h2 id="before" className="text-2xl font-semibold">
                Before you start
              </h2>
              <ul className="mt-3 list-disc space-y-2 pl-6 text-lg">
                <li>
                  With the real AI, each message goes to {home.company}, the company that runs it, together with the
                  chat so far and the details below.
                </li>
                <li>
                  If you ask for feedback on an assignment, your answer and the task go to {home.company} too, without
                  the details below.
                </li>
                <li>
                  Photos, and pages of your own PDFs, are only sent if you choose them. We ask you separately before the
                  first time.
                </li>
                <li>Later, in Settings, you can let it use your practice results. That is off until you turn it on.</li>
                <li>We never add your name, email, age, city or school from your account.</li>
                <li>{home.company} does not normally train its AI on this, and normally deletes it within 30 days.</li>
                <li>
                  VIDYORA keeps your chats until you delete them, turn this off or delete your account. Assignments and
                  their feedback stay until you delete them or your account.
                </li>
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
      </StudentFrame>
    </div>
  );
}

function PracticeNote() {
  return (
    <p className="mt-6 rounded-2xl border-2 border-dashed bg-white border-evergreen/75 p-4 text-lg">
      <strong>Practice mode.</strong> The real AI is not connected yet. Answers are samples, and nothing you type leaves
      VIDYORA.
    </p>
  );
}

function Details({ home }: { home: ChatHome }) {
  return (
    <details className="panel mt-4 p-5 text-lg sm:p-6">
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
        This comes from the chat’s settings, your roadmap and{" "}
        <Link href="/profile" className="underline underline-offset-4">
          your profile
        </Link>
        , where you can change or remove it.
      </p>
    </details>
  );
}
