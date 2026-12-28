"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";

const GROUPS = [
  {
    name: "Menu",
    pages: [
      ["/dashboard", "Dashboard", "M4 15 16 5l12 10v12H4zM13 27v-8h6v8"],
      ["/plan", "Plan", "M5 7h22v20H5zM5 13h22M11 4v5M21 4v5M11 20l3 3 6-6"],
      ["/roadmap", "Roadmap", "M7 27h12a5 5 0 0 0 0-10h-6a5 5 0 0 1 0-10h12M25 4v6M7 24v6"],
      ["/careers", "Careers", "M4 10h24v16H4zM11 10V6h10v4M4 17h24"],
      ["/learn", "Learn", "M16 9C12 6 8 6 4 7v18c4-1 8-1 12 2 4-3 8-3 12-2V7c-4-1-8-1-12 2zM16 9v18"],
      ["/practice", "Practice", "M9 5h14v23H9zM13 12h6M13 17h6M13 22h3M13 3h6v4h-6z"],
      ["/exams", "Exams", "M5 7h22v20H5zM5 13h22M11 4v5M21 4v5M16 16v5l3 2"],
      ["/scholarships", "Scholarships", "M3 12 16 6l13 6-13 6zM8 15v7c5 4 11 4 16 0v-7M29 12v8"],
      ["/chat", "Chat", "M5 6h22v16H15l-6 5v-5H5z"],
      ["/news", "News", "M4 7h19v20H7a3 3 0 0 1-3-3zM23 13h5v11a3 3 0 0 1-3 3h-2M9 13h9M9 18h9M9 22h5"],
    ],
  },
  {
    name: "About you",
    pages: [
      ["/skills", "Skills", "M16 4l10 4v8c0 6-4 10-10 12C10 26 6 22 6 16V8zM11 16l4 4 6-7"],
      ["/resume", "Resume", "M8 4h11l6 6v18H8zM19 4v6h6M12 16h9M12 21h9"],
      ["/profile", "Profile", "M16 16a5.500 5.500 0 1 0 0-11 5.500 5.500 0 0 0 0 11zM5 28c1-6 5-8 11-8s10 2 11 8"],
      ["/account", "Account", "M7 14h18v13H7zM11 14V10a5 5 0 0 1 10 0v4M16 19v3"],
    ],
  },
] as const;

// On phones the last three links share a row.
const LAST_ROW = "max-lg:col-span-2 max-lg:min-h-11 max-lg:justify-center max-lg:gap-2";
const PHONE: Partial<Record<string, string>> = {
  "/profile": "max-lg:hidden",
  "/resume": "max-lg:hidden",
  "/news": LAST_ROW,
  "/skills": LAST_ROW,
  "/account": LAST_ROW,
};

type Props = { className?: string; look?: "side" | "plain" };

/**
 * "side" is the list beside the pages, which becomes a small grid on phones. There the circle with
 * the student's letter opens the profile, and the Skills page opens the resume, so the grid leaves
 * them out.
 */
export function MainMenu(props: Props) {
  // The address is not known yet while a page such as /careers/[slug] is prepared in advance.
  return (
    <Suspense fallback={<Links {...props} here="" />}>
      <LinksHere {...props} />
    </Suspense>
  );
}

function LinksHere(props: Props) {
  return <Links {...props} here={usePathname()} />;
}

function Links({ className = "", look = "plain", here }: Props & { here: string }) {
  const side = look === "side";
  return (
    <nav aria-label="Main" className={side ? `grid grid-cols-6 gap-1 lg:block ${className}` : className}>
      {GROUPS.map(({ name, pages }) => (
        <div key={name} className={side ? "contents lg:mb-2 lg:block" : "contents"}>
          {side && <p className="mb-1 px-3 text-evergreen/75 max-lg:hidden">{name}</p>}
          {pages.map(([href, page, shape]) => (
            <Link
              key={href}
              href={href}
              aria-current={here === href || here.startsWith(`${href}/`) ? "page" : undefined}
              className={`flex items-center rounded-lg -outline-offset-3 hover:bg-mist aria-[current]:font-semibold ${
                side
                  ? "gap-1 py-2 text-sm aria-[current]:bg-mist aria-[current]:text-ocean lg:min-h-10 lg:flex-row lg:gap-3 lg:px-3 lg:py-1.5 lg:text-lg"
                  : "min-h-11 gap-2 px-3 aria-[current]:bg-mist aria-[current]:text-ocean"
              } ${side ? (PHONE[href] ?? "flex-col max-lg:col-span-2") : ""}`}
            >
              <svg
                viewBox="0 0 32 32"
                aria-hidden="true"
                className="size-6 shrink-0"
                fill="none"
                stroke="currentColor"
                strokeWidth="2.200"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d={shape} />
              </svg>
              {page}
            </Link>
          ))}
        </div>
      ))}
    </nav>
  );
}
