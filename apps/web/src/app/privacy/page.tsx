import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";

export const metadata: Metadata = { title: "Privacy | VIDYORA" };

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-10 space-y-3">
      <h2 className="text-2xl font-semibold">{title}</h2>
      {children}
    </section>
  );
}

const List = ({ children }: { children: ReactNode }) => <ul className="list-disc space-y-2 pl-6">{children}</ul>;

// Keep this page true: change it together with what is stored, sent or deleted.
export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-3xl px-5 py-7 pb-20 text-lg sm:px-10">
      <Link href="/" aria-label="VIDYORA home page">
        <BrandLogo />
      </Link>
      <h1 className="type-display mt-14 text-4xl sm:text-5xl">Your privacy</h1>
      <p className="mt-6">
        We use what we keep to help you study. We do not sell it, we do not add ads, and we do not follow you on other
        websites.
      </p>
      <p className="mt-4 rounded-lg bg-mist px-5 py-4">
        VIDYORA is online for testing and not open to the public yet. A lawyer still has to check this page. Changed on 30 December 2026.
      </p>

      <Part title="What we keep">
        <List>
          <li>Your name, your email address, and your password in a scrambled form that we cannot read.</li>
          <li>If you never confirm your email address, we delete that account after about a week.</li>
          <li>That you are 18 or over. We check your date of birth once and do not keep it.</li>
          <li>What you tell us in your profile, such as your education, interests and study time.</li>
          <li>
            What you do here: your goal, roadmap, study plan, practice answers, writing, projects, resume and the things
            you save.
          </li>
          <li>PDFs you add, your place in them and your notes.</li>
          <li>Your chats with the AI, with the photos and PDF pages you send.</li>
          <li>When you logged in or changed your password, to keep your account safe.</li>
        </List>
        <p>What you tick to find scholarships that fit you stays in your browser. We never receive it.</p>
      </Part>

      <Part title="Who else receives something">
        <List>
          <li>
            <strong>Anthropic</strong>, the company behind the AI, only after you agree. It receives your messages,
            writing you ask feedback on, the photos and pages you send, and the facts about you that VIDYORA shows you
            first. We never add your name or email address.
          </li>
          <li>
            <strong>YouTube</strong>, only when you press “Play the video”. It then learns your internet address and may
            show ads. YouTube’s own privacy rules apply.
          </li>
          <li>
            <strong>Vercel, Render and Neon</strong>, the companies that run VIDYORA for us. Vercel runs the website,
            Render the program behind it, and Neon the database. The program and the database are in Singapore.
          </li>
          <li>
            <strong>Brevo</strong>, the company that sends our emails. It receives your email address and the text of
            each email.
          </li>
        </List>
        <p>Links to other websites open those websites, which have their own rules.</p>
      </Part>

      <Part title="Cookies">
        <List>
          <li>One keeps you logged in, for up to 30 days. It stops working if you stay away for 7 days.</li>
          <li>One remembers your time zone for up to a year, only outside India, so that “today” is the right day.</li>
        </List>
        <p>Neither is used for ads.</p>
      </Part>

      <Part title="Your internet address">
        <p>
          We use it to stop people who guess passwords or make many accounts. We count tries under a scrambled form of the
          address, and each count ends within a day. It is not linked to your account.
        </p>
      </Part>

      <Part title="What you can do">
        <List>
          <li>Download what we keep about you, on your Account page.</li>
          <li>Correct your name and profile at any time.</li>
          <li>Turn the AI off. This deletes your chats, with their photos and pages.</li>
          <li>
            Delete your account. Everything linked to you is removed at once. Locked safety copies of the database are
            kept on the computer of VIDYORA’s owner for up to 30 days.
          </li>
        </List>
      </Part>

      <Part title="Under 18">
        <p>VIDYORA is only for people aged 18 or over for now.</p>
      </Part>

      <Part title="Questions">
        <p>An address for privacy questions will be here before VIDYORA opens.</p>
      </Part>
    </main>
  );
}
