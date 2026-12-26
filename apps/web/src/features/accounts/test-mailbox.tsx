/** While VIDYORA is being built, emails never leave this computer. The finished website doesn't include this. */
export function TestMailbox() {
  if (process.env.NODE_ENV === "production") return null;
  return (
    <p className="rounded-lg bg-mist p-5 text-lg">
      VIDYORA is still being built, so this email is not in your real inbox. Open it in the{" "}
      <a href="http://localhost:8025" target="_blank" rel="noreferrer" className="font-semibold underline underline-offset-4">
        test mailbox
        <span className="sr-only"> (opens in a new tab)</span>
      </a>
      .
    </p>
  );
}
