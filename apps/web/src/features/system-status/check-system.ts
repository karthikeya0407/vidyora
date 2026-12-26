export type StopState = "checking" | "working" | "down" | "unknown";

export type SystemState = {
  backend: StopState;
  database: StopState;
  help: string | null;
};

export const CHECKING: SystemState = { backend: "checking", database: "checking", help: null };

const BACKEND_DOWN: SystemState = {
  backend: "down",
  database: "unknown",
  help: "The backend is not answering. Start Docker Desktop, then run scripts\\start.ps1.",
};

const DATABASE_HELP: Record<string, string> = {
  unavailable: "The database has stopped. Run scripts\\start.ps1 to start it again.",
  needs_migration: "The database needs its latest structure. Run scripts\\start.ps1 to update it.",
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
