import Link from "next/link";

const PAGES = [
  ["/dashboard", "Dashboard"],
  ["/roadmap", "Roadmap"],
  ["/careers", "Careers"],
  ["/learn", "Learn"],
  ["/chat", "Ask AI"],
  ["/profile", "Profile"],
  ["/account", "Account"],
] as const;

export function MainMenu({ className }: { className: string }) {
  return (
    <nav aria-label="Main" className={className}>
      {PAGES.map(([href, name]) => (
        <Link key={href} href={href} className="py-2 underline-offset-4 hover:underline">
          {name}
        </Link>
      ))}
    </nav>
  );
}
