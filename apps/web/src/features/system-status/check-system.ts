export type StopState = "checking" | "working" | "down" | "unknown";

export type SystemState = {
  backend: StopState;
  database: StopState;
  help: string | null;
};

export const CHECKING: SystemState = { backend: "checking", database: "checking", help: null };

// Only while building VIDYORA. A visitor cannot start anything.
const ON_THIS_COMPUTER =
  process.env.NODE_ENV === "development" ? " On this computer, start Docker Desktop and run scripts\\start.ps1." : "";

const BACKEND_DOWN: SystemState = {
  backend: "down",
  database: "unknown",
  help: `The backend is not answering. After a quiet time it can need a minute or more to wake up. This page keeps checking.${ON_THIS_COMPUTER}`,
};

const DATABASE_HELP: Record<string, string> = {
  unavailable: `The database has stopped. Please come back a little later.${ON_THIS_COMPUTER}`,
  needs_migration: `The database needs its latest structure. Please come back a little later.${ON_THIS_COMPUTER}`,
};

/** Asks the backend for its health and turns the answer into something we can show. */
export async function checkSystem(signal?: AbortSignal): Promise<SystemState> {
  let database: unknown;
  try {
    const response = await fetch("/api/health/ready", { cache: "no-store", signal });
    // A 503 with a readable answer means the backend works but the database does not.
    database = (await response.json())?.database;
  } catch {
    return BACKEND_DOWN;
  }
  if (database === "ok") return { backend: "working", database: "working", help: null };
  if (typeof database === "string" && database in DATABASE_HELP) {
    return { backend: "working", database: "down", help: DATABASE_HELP[database] };
  }
  return BACKEND_DOWN;
}
