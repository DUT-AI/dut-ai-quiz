"use client";

import React from "react";
import Image from "next/image";
import ReactMarkdown, { type Components, type ExtraProps } from "react-markdown";
import type { Plugin } from "unified";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeRaw from "rehype-raw";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";
import { motion, AnimatePresence } from "framer-motion";
import { X } from "lucide-react";
import { rehypeHeadingIds } from "@/features/lessons/utils/theory-parser";
import { CodeBlock } from "@/features/lessons/components/code-block";
import { MermaidBlock } from "@/features/lessons/components/mermaid-block";
import { isUnoptimizableImageSrc } from "@/lib/utils";

interface MarkdownProps {
  content: string;
  className?: string;
  highlightChunks?: string[];
}

type HighlightRange = { start: number; end: number };
const EMPTY_HIGHLIGHTS: string[] = [];

type MarkdownCodeProps = React.ComponentPropsWithoutRef<"code"> &
  ExtraProps & {
    inline?: boolean;
  };

// Allow standard safe HTML plus <aside> callouts and math/code classes; strips <script>, <iframe>, on* handlers, javascript: URLs
const markdownSanitizeSchema = {
  ...defaultSchema,
  tagNames: [...(defaultSchema.tagNames || []), "aside"],
  attributes: {
    ...defaultSchema.attributes,
    code: [...(defaultSchema.attributes?.code || []), "className"],
    span: [...(defaultSchema.attributes?.span || []), "className"],
    div: [...(defaultSchema.attributes?.div || []), "className"],
    pre: [...(defaultSchema.attributes?.pre || []), "className"],
  },
};

function normalizeWithOffsets(value: string) {
  let text = "";
  const offsets: number[] = [];
  for (let index = 0; index < value.length; index++) {
    const char = value[index];
    if (/\s/.test(char)) {
      if (text && !text.endsWith(" ")) {
        text += " ";
        offsets.push(index);
      }
    } else {
      text += char;
      offsets.push(index);
    }
  }
  if (text.endsWith(" ")) {
    text = text.slice(0, -1);
    offsets.pop();
  }
  return { text, offsets };
}

function findHighlightRanges(content: string, chunks: string[]): HighlightRange[] {
  const source = normalizeWithOffsets(content);
  const ranges: HighlightRange[] = [];

  for (const chunk of chunks) {
    const normalized = normalizeWithOffsets(preprocessMath(chunk)).text;
    if (!normalized) continue;

    const parts = source.text.includes(normalized)
      ? [normalized]
      : preprocessMath(chunk)
          .split(/\n\s*\n/)
          .map((part) => normalizeWithOffsets(part).text)
          .filter(Boolean);

    for (const part of parts) {
      const index = source.text.indexOf(part);
      if (index < 0) continue;
      ranges.push({
        start: source.offsets[index],
        end: source.offsets[index + part.length - 1] + 1,
      });
    }
  }
  return ranges;
}

const PreContext = React.createContext<boolean>(false);

const MarkdownCode = ({
  node: _node,
  inline,
  className,
  children,
  ...props
}: MarkdownCodeProps) => {
  const isBlock = React.useContext(PreContext);
  const match = /language-(\w+)/.exec(className || "");
  const lang = match ? match[1] : "";
  const codeString = String(children).replace(/\n$/, "");

  if (isBlock || (!inline && match)) {
    if (lang === "mermaid") {
      return <MermaidBlock code={codeString} />;
    }
    return <CodeBlock code={codeString} language={lang || "plaintext"} />;
  }

  return (
    <code
      className="font-mono text-sm font-semibold text-pink-600 dark:text-pink-400 bg-slate-100 dark:bg-slate-800/80 border border-slate-200/50 dark:border-zinc-700/50 px-1.5 py-0.5 rounded-md"
      {...props}
    >
      {children}
    </code>
  );
};

function MarkdownImage({
  src,
  alt,
  onClick,
}: {
  src?: string | Blob;
  alt?: string;
  onClick?: () => void;
}) {
  if (!src || typeof src !== "string") return null;
  return (
    <Image
      src={src}
      alt={alt || ""}
      width={0}
      height={0}
      sizes="(max-width: 768px) 100vw, 800px"
      unoptimized={isUnoptimizableImageSrc(src)}
      onClick={onClick}
      className="mx-auto rounded-2xl border border-slate-200/80 dark:border-zinc-800 shadow-md hover:shadow-xl transition-all duration-300 cursor-pointer my-4 w-auto max-w-full h-auto"
    />
  );
}

function extractTextFromChildren(children: React.ReactNode): string {
  return React.Children.toArray(children)
    .map((child) => {
      if (typeof child === "string") return child;
      if (React.isValidElement<{ children?: unknown }>(child)) {
        return typeof child.props.children === "string" ? child.props.children : "";
      }
      return "";
    })
    .join("")
    .trim();
}

export const markdownComponents: Components = {
  h1: ({ children, id }) => (
    <h1
      id={id}
      className="text-2xl md:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white mt-8 mb-4 leading-tight scroll-mt-24"
    >
      {children}
    </h1>
  ),
  h2: ({ children, id }) => (
    <h2
      id={id}
      className="text-xl md:text-2xl font-bold tracking-tight text-slate-900 dark:text-white mt-6 mb-3 pb-1 border-b border-slate-200 dark:border-slate-700 scroll-mt-24"
    >
      {children}
    </h2>
  ),
  h3: ({ children, id }) => (
    <h3
      id={id}
      className="text-lg md:text-xl font-bold tracking-tight text-slate-900 dark:text-white mt-5 mb-2 scroll-mt-24"
    >
      {children}
    </h3>
  ),
  h4: ({ children, id }) => (
    <h4
      id={id}
      className="text-base md:text-lg font-bold tracking-tight text-slate-800 dark:text-slate-200 mt-4 mb-2 pl-3 border-l-2 border-slate-300 dark:border-slate-600 scroll-mt-24"
    >
      {children}
    </h4>
  ),
  p: ({ children }) => <p className="leading-relaxed my-3 break-words">{children}</p>,
  ul: ({ children }) => (
    <ul className="my-3 list-disc pl-6 space-y-1.5 leading-relaxed">{children}</ul>
  ),
  ol: ({ children }) => (
    <ol className="my-3 list-decimal pl-6 space-y-1.5 leading-relaxed">{children}</ol>
  ),
  li: ({ children }) => <li className="my-1 leading-relaxed break-words">{children}</li>,
  a: ({ children, href }) => {
    let finalHref = href;
    if (href === "url" || !href) {
      const text = extractTextFromChildren(children);
      if (text.startsWith("http://") || text.startsWith("https://")) {
        finalHref = text;
      }
    }

    return (
      <a
        href={finalHref}
        target="_blank"
        rel="noopener noreferrer"
        className="text-emerald-600 dark:text-emerald-400 hover:text-emerald-500 dark:hover:text-emerald-300 underline underline-offset-4 decoration-emerald-600/30 hover:decoration-emerald-500 transition-colors font-medium break-all"
      >
        {children}
      </a>
    );
  },
  strong: ({ children }) => (
    <strong className="font-bold text-slate-900 dark:text-white">{children}</strong>
  ),
  em: ({ children }) => (
    <em className="italic text-slate-600 dark:text-slate-400">{children}</em>
  ),
  blockquote: ({ children }) => (
    <div className="relative pl-10 pr-4 py-4 my-6 rounded-2xl bg-gradient-to-r from-slate-50/80 to-slate-100/30 dark:from-slate-900/40 dark:to-slate-900/10 border-l-4 border-emerald-500 shadow-sm">
      <div className="absolute left-3 top-4 text-emerald-500/40 dark:text-emerald-500/30 select-none">
        <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
          <path d="M13 14.725c0-5.141 3.892-10.519 10-11.725l.944 2c-3.077 1.183-4.944 3.388-4.944 6.5h4v9h-10v-5.775zm-13 0c0-5.141 3.892-10.519 10-11.725l.944 2c-3.077 1.183-4.944 3.388-4.944 6.5h4v9h-10v-5.775z" />
        </svg>
      </div>
      <blockquote className="italic text-slate-650 dark:text-slate-350 m-0 leading-relaxed">
        {children}
      </blockquote>
    </div>
  ),
  aside: ({ children }) => (
    <div className="relative pl-10 pr-4 py-4 my-6 rounded-2xl bg-emerald-50/30 dark:bg-emerald-950/[0.04] border-l-4 border-emerald-500/80 dark:border-emerald-500/60 shadow-sm">
      <div className="absolute left-3 top-4 text-emerald-500/80 dark:text-emerald-500/60 select-none">
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
      </div>
      <aside className="text-slate-750 dark:text-slate-300 font-normal leading-relaxed m-0">
        {children}
      </aside>
    </div>
  ),
  table: ({ children }) => (
    <div className="overflow-x-auto theory-scrollbar my-6 rounded-2xl border border-zinc-200 dark:border-[#2A3E5A] shadow-md bg-white dark:bg-[#1C2B40] transition-all duration-300">
      <table className="w-full border-collapse text-left">{children}</table>
    </div>
  ),
  thead: ({ children }) => (
    <thead className="bg-emerald-50/80 dark:bg-[#18352B] border-b border-zinc-200 dark:border-[#1E4E3C] select-none">
      {children}
    </thead>
  ),
  tbody: ({ children }) => (
    <tbody className="divide-y divide-zinc-200/60 dark:divide-[#253952]/80">
      {children}
    </tbody>
  ),
  tr: ({ children }) => (
    <tr className="group odd:bg-white even:bg-zinc-50/40 dark:odd:bg-[#182638] dark:even:bg-[#1F3148] hover:bg-emerald-50/50 dark:hover:bg-[#163D2E] transition-all duration-150">
      {children}
    </tr>
  ),
  th: ({ children, style, node: _node, ...props }) => (
    <th
      style={style}
      className="px-4 py-3 font-semibold text-emerald-900 dark:text-emerald-300 tracking-wide border-r border-zinc-200/60 dark:border-[#1E4E3C]/60 last:border-r-0"
      {...props}
    >
      {children}
    </th>
  ),
  td: ({ children, style, node: _node, ...props }) => (
    <td
      style={style}
      className="px-4 py-3 text-zinc-700 dark:text-zinc-200 font-normal leading-relaxed border-r border-zinc-200/40 dark:border-[#253952] last:border-r-0 group-hover:text-emerald-800 dark:group-hover:text-emerald-300 transition-colors"
      {...props}
    >
      {children}
    </td>
  ),
  img: ({ src, alt }) => <MarkdownImage src={src} alt={alt} />,
  pre: ({ children }) => (
    <PreContext.Provider value={true}>
      <div className="my-4 not-prose">{children}</div>
    </PreContext.Provider>
  ),
  code: MarkdownCode,
};

const normalizeTabs = (text: string) => {
  if (!text) return "";
  return text.replace(/\t/g, "    ");
};

const remarkDisableIndentedCode: Plugin = function () {
  const data = this.data() as {
    micromarkExtensions?: Array<Record<string, unknown>>;
  };
  const extensions = data.micromarkExtensions || (data.micromarkExtensions = []);
  extensions.push({
    disable: { null: ["codeIndented"] },
  });
};

const preprocessMath = (text: string) => {
  if (!text) return "";
  const normalized = normalizeTabs(text);
  return normalized.replace(
    /([ \t]*)\$\$([\s\S]+?)\$\$/g,
    (_match, indent: string, math: string, offset: number, string: string) => {
      const prevChar = offset > 0 ? string[offset - 1] : "\n";
      const isStartOfLine = prevChar === "\n" || prevChar === "\r" || offset === 0;
      const lineIndent = isStartOfLine ? indent : "";
      const trimmed = math.trim();
      const mathLines = trimmed
        .split("\n")
        .map((line: string) => `${lineIndent}${line.trim()}`)
        .join("\n");

      return `\n\n${lineIndent}$$\n${mathLines}\n${lineIndent}$$\n\n`;
    }
  );
};

type HighlightableTag = "p" | "ul" | "ol" | "blockquote" | "table" | "pre";
const HIGHLIGHTABLE_TAGS: HighlightableTag[] = [
  "p",
  "ul",
  "ol",
  "blockquote",
  "table",
  "pre",
];

function wrapHighlightComponent<T extends HighlightableTag>(
  tag: T,
  Original: Components[T],
  highlightRanges: HighlightRange[]
): NonNullable<Components[T]> {
  const Wrapped = ({ node, ...props }: React.ComponentPropsWithoutRef<T> & ExtraProps) => {
    const element =
      typeof Original === "function"
        ? (Original as (p: React.ComponentPropsWithoutRef<T> & ExtraProps) => React.ReactNode)({
            node,
            ...(props as React.ComponentPropsWithoutRef<T>),
          })
        : React.createElement(tag, props);
    const start = node?.position?.start?.offset;
    const end = node?.position?.end?.offset;
    const marked =
      typeof start === "number" &&
      typeof end === "number" &&
      highlightRanges.some((range) => start < range.end && end > range.start);
    return marked ? (
      <div
        data-reference-highlight
        className="rounded-xl border-l-4 border-amber-400 bg-amber-100/70 px-3 py-1 dark:bg-amber-400/15"
      >
        {element}
      </div>
    ) : (
      element
    );
  };
  return Wrapped as NonNullable<Components[T]>;
}

export const Markdown = React.memo(function Markdown({
  content,
  className = "",
  highlightChunks = EMPTY_HIGHLIGHTS,
}: MarkdownProps) {
  const [activeImg, setActiveImg] = React.useState<string | null>(null);
  const preparedContent = React.useMemo(() => preprocessMath(content), [content]);
  const highlightRanges = React.useMemo(
    () => findHighlightRanges(preparedContent, highlightChunks),
    [preparedContent, highlightChunks]
  );

  const customComponents = React.useMemo<Components>(() => {
    const components: Components = {
      ...markdownComponents,
      img: ({ src, alt }) => (
        <MarkdownImage
          src={src}
          alt={alt}
          onClick={() => typeof src === "string" && src && setActiveImg(src)}
        />
      ),
    };

    if (highlightRanges.length) {
      for (const tag of HIGHLIGHTABLE_TAGS) {
        (components as Record<string, unknown>)[tag] = wrapHighlightComponent(
          tag,
          components[tag],
          highlightRanges
        );
      }
    }
    return components;
  }, [highlightRanges]);

  return (
    <div className={`theory-markdown-content ${className}`}>
      <style
        dangerouslySetInnerHTML={{
          __html: `
          .theory-markdown-content .katex-display {
            margin-top: 1rem;
            margin-bottom: 1rem;
            padding: 0.5rem;
            overflow-x: auto;
            overflow-y: hidden;
            user-select: all;
            text-align: center !important;
            display: block !important;
          }
          .theory-markdown-content p:has(.katex-display) {
            text-align: center !important;
          }
          .theory-markdown-content .katex {
            font-size: 1.05em;
            user-select: all;
            max-width: 100%;
            overflow-x: auto;
            overflow-y: hidden;
            vertical-align: middle;
          }
          .theory-markdown-content .katex-display .katex {
            font-size: 1.25em !important;
          }
          .theory-markdown-content > *:first-child {
            margin-top: 0 !important;
          }
          .theory-markdown-content p:first-of-type {
            margin-top: 0;
          }
          .theory-markdown-content p:last-of-type {
            margin-bottom: 0;
          }
        `,
        }}
      />
      <ReactMarkdown
        remarkPlugins={[remarkDisableIndentedCode, remarkGfm, remarkMath]}
        rehypePlugins={[
          rehypeRaw,
          [rehypeSanitize, markdownSanitizeSchema],
          rehypeKatex,
          rehypeHeadingIds,
        ]}
        components={customComponents}
      >
        {preparedContent}
      </ReactMarkdown>

      <AnimatePresence>
        {activeImg && (
          <div
            className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-sm cursor-zoom-out"
            onClick={() => setActiveImg(null)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.2 }}
              className="relative w-[80vw] h-[80vh] flex items-center justify-center"
              onClick={(e) => e.stopPropagation()}
            >
              <Image
                src={activeImg}
                alt="Enlarged view"
                fill
                sizes="80vw"
                unoptimized={isUnoptimizableImageSrc(activeImg)}
                className="object-contain rounded-2xl shadow-2xl border border-white/10"
              />
              <button
                onClick={() => setActiveImg(null)}
                className="absolute -top-12 right-0 text-white/70 hover:text-white transition-colors bg-white/10 hover:bg-white/20 p-2 rounded-full"
              >
                <X className="size-6" />
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
});
