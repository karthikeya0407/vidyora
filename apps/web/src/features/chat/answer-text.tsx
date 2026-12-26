import "katex/dist/katex.min.css";
import { memo } from "react";
import Markdown, { type Components } from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";

const isWideMaths = (node?: { properties: { className?: unknown } }) =>
  Array.isArray(node?.properties.className) && node.properties.className.includes("katex-display");

// The page has its own headings above an answer, so the AI's start at level 3.
const PARTS: Components = {
  h1: ({ children }) => <h3>{children}</h3>,
  h2: ({ children }) => <h3>{children}</h3>,
  h3: ({ children }) => <h4>{children}</h4>,
  h4: ({ children }) => <h5>{children}</h5>,
  // Wide parts scroll by themselves, also with the keyboard.
  pre: ({ children }) => <pre tabIndex={0}>{children}</pre>,
  table: ({ children }) => (
    <div className="answer-table" tabIndex={0} role="group" aria-label="Table">
      <table>{children}</table>
    </div>
  ),
  span: ({ node, ...props }) => <span {...props} tabIndex={isWideMaths(node) ? 0 : undefined} />,
};

/** Shows an AI's answer. HTML in it stays plain text, and links and pictures are left out. */
export const AnswerText = memo(function AnswerText({ children }: { children: string }) {
  return (
    <div className="answer">
      <Markdown
        remarkPlugins={[remarkGfm, [remarkMath, { singleDollarTextMath: false }]]}
        rehypePlugins={[[rehypeKatex, { errorColor: "currentColor" }]]}
        disallowedElements={["a", "img", "input"]}
        unwrapDisallowed
        components={PARTS}
      >
        {children}
      </Markdown>
    </div>
  );
});
