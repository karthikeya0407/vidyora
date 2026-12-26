import Link from "next/link";
import { unstable_rethrow } from "next/navigation";
import { getCurrentUser } from "@/lib/current-user";

/** The student's first letter and name. It stays away if the backend does not answer, so the menu still works. */
export async function You() {
  const name = await getCurrentUser().then(
    (user) => user.display_name,
    (problem) => {
      unstable_rethrow(problem);
      return null;
    },
  );
  if (!name) return null;
  return (
    <Link href="/profile" className="flex items-center gap-3 rounded-full text-lg font-semibold">
      <span className="sr-only">Signed in as </span>
      <span
        aria-hidden="true"
        className="order-2 grid size-11 shrink-0 place-items-center rounded-full bg-ocean text-white uppercase"
      >
        {[...name][0]}
      </span>
      <span className="max-w-40 truncate max-lg:sr-only">{name}</span>
    </Link>
  );
}
