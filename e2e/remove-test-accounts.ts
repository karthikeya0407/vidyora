import { execFileSync } from "node:child_process";
import path from "node:path";

/** Deletes only accounts made by these tests: e2e-...@example.com */
export default function removeTestAccounts() {
  execFileSync(
    "docker",
    ["compose", "exec", "-T", "db", "sh", "-c",
      `psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "DELETE FROM users WHERE email LIKE 'e2e-%@example.com'"`],
    { cwd: path.resolve(__dirname, ".."), stdio: "inherit" },
  );
}
