/** Where to find help. The AI is told to mention it, so show it on every page with AI answers. */
export function Help() {
  return (
    <aside aria-labelledby="help" className="mt-10 text-lg">
      <h2 id="help" className="text-xl font-semibold">
        Feeling very low or unsafe?
      </h2>
      <p className="mt-1">
        Please talk to someone you trust now. In India, call{" "}
        <a href="tel:14416" className="font-semibold underline underline-offset-4">
          Tele MANAS on 14416
        </a>
        , the government’s free helpline, at any hour. In danger, call{" "}
        <a href="tel:112" className="font-semibold underline underline-offset-4">
          112
        </a>
        . In another country, call your local emergency number.
      </p>
    </aside>
  );
}
