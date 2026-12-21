import { test, expect } from "@playwright/test";

// Playwright unit runner transpiles .spec.ts to CommonJS; use native ESM dynamic import
// to load ESM-only unified/remark/rehype packages without triggering ERR_REQUIRE_ESM.
const importEsm = <T = Record<string, unknown>>(specifier: string): Promise<T> =>
  (new Function("s", "return import(s)") as (s: string) => Promise<T>)(specifier);

async function renderMarkdownAst(md: string): Promise<string> {
  const [
    { unified },
    { default: remarkParse },
    { default: remarkGfm },
    { default: remarkMath },
    { default: remarkRehype },
    { default: rehypeRaw },
    { default: rehypeSanitize, defaultSchema },
    { default: rehypeKatex },
  ] = await Promise.all([
    importEsm<{ unified: () => { use: (...args: unknown[]) => unknown; parse: (s: string) => unknown; run: (t: unknown) => Promise<unknown> } }>("unified"),
    importEsm<{ default: unknown }>("remark-parse"),
    importEsm<{ default: unknown }>("remark-gfm"),
    importEsm<{ default: unknown }>("remark-math"),
    importEsm<{ default: unknown }>("remark-rehype"),
    importEsm<{ default: unknown }>("rehype-raw"),
    importEsm<{ default: unknown; defaultSchema: { tagNames?: string[]; attributes?: Record<string, unknown[]> } }>("rehype-sanitize"),
    importEsm<{ default: unknown }>("rehype-katex"),
  ]);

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

  type Processor = {
    use: (...args: unknown[]) => Processor;
    parse: (s: string) => unknown;
    run: (t: unknown) => Promise<unknown>;
  };

  const processor = (unified() as unknown as Processor)
    .use(remarkParse)
    .use(remarkGfm)
    .use(remarkMath)
    .use(remarkRehype, { allowDangerousHtml: true })
    .use(rehypeRaw)
    .use(rehypeSanitize, markdownSanitizeSchema)
    .use(rehypeKatex);

  const tree = await processor.run(processor.parse(md));
  return JSON.stringify(tree);
}

test.describe("Markdown math & sanitize pipeline", () => {
  test("render đúng công thức inline $...$ và block $$...$$ qua KaTeX, không để sót ký tự $ thô", async () => {
    const md = [
      "- Nếu $\\hat{y} \\to 1$: $-\\ln(1) = 0 \\implies$ Mất mát bằng $0$.",
      "",
      "$$",
      "L = -\\ln(1 - \\hat{y})",
      "$$",
    ].join("\n");

    const serialized = await renderMarkdownAst(md);
    expect(serialized).toContain('"katex"');
    expect(serialized).toContain('"katex-display"');
    expect(serialized).not.toContain("$");
  });

  test("chặn XSS (<script>, onerror, javascript: URL) nhưng vẫn giữ <aside>", async () => {
    const md = [
      "<aside>Ghi chú hợp lệ</aside>",
      '<script>alert("xss")</script>',
      '<img src="x" onerror="alert(1)" />',
      "[click](javascript:alert(1))",
    ].join("\n\n");

    const serialized = await renderMarkdownAst(md);
    expect(serialized).toContain('"tagName":"aside"');
    expect(serialized).not.toContain('"tagName":"script"');
    expect(serialized).not.toContain("onerror");
    expect(serialized).not.toContain("javascript:");
  });
});
