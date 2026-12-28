import Link from "next/link";
import { ParticleScene } from "@/features/home/particle-scene";

const MENU = [
  { href: "/register", label: "Create your account" },
  { href: "/login", label: "Log in" },
  { href: "/privacy", label: "Privacy" },
  { href: "/status", label: "System status" },
] as const;

export default function HomePage() {
  return (
    <main className="home">
      <ParticleScene />

      <button type="button" popoverTarget="menu" className="home-menu-button">
        <span aria-hidden="true" className="home-dots" />
        Menu
      </button>
      <nav id="menu" popover="auto" aria-label="Main" className="home-menu">
        {MENU.map(({ href, label }) => (
          <Link key={href} href={href} className="block py-2 text-2xl underline-offset-4 hover:underline">
            {label}
          </Link>
        ))}
      </nav>
      <Link href="/login" className="home-login">
        Log in
      </Link>

      {/* The name in plain text until the original logo file arrives. */}
      <p className="home-name">VIDYORA</p>

      <h1 className="home-title">
        <span className="mb-3 block font-mono text-base tracking-normal text-ocean sm:text-lg">
          Every student has a dream.
        </span>{" "}
        {["Every dream", "deserves", "a roadmap."].map((line) => (
          <span key={line} className="home-line">
            <span>{line} </span>
          </span>
        ))}
      </h1>

      <div className="home-start">
        <p className="font-mono text-sm leading-relaxed text-balance text-evergreen/80">
          Tell VIDYORA where you are now and what you want to become. It starts with six short questions.
        </p>
        <Link href="/register" className="home-join">
          Create your account
        </Link>
      </div>
    </main>
  );
}
