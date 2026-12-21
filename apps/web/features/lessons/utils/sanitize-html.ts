/**
 * Sanitizer cho HTML/SVG render qua dangerouslySetInnerHTML ở nhóm lessons.
 *
 * - sanitizeCodeHtml: chỉ giữ `<span class="...">` (output của highlight.js),
 *   mọi `<` khác bị escape. Chạy được cả server lẫn client.
 * - sanitizeMermaidSvg: parse SVG bằng DOMParser, giữ nguyên style/foreignObject
 *   để diagram không vỡ layout, nhưng loại script, event handler (on*) và
 *   javascript:/vbscript: URL. Chỉ chạy trong browser (Mermaid render ở client).
 */

const SPAN_OPEN_RE = /^<span class="[A-Za-z0-9_ \-]+">/;

export function sanitizeCodeHtml(html: string): string {
  if (!html) return "";

  let result = "";
  let index = 0;

  while (index < html.length) {
    const rest = html.slice(index);

    if (rest.startsWith("<")) {
      const open = rest.match(SPAN_OPEN_RE);
      if (open) {
        result += open[0];
        index += open[0].length;
        continue;
      }
      if (rest.startsWith("</span>")) {
        result += "</span>";
        index += "</span>".length;
        continue;
      }
      // Thẻ không được phép -> escape dấu <, phần text còn lại vẫn an toàn.
      result += "&lt;";
      index += 1;
      continue;
    }

    result += html[index];
    index += 1;
  }

  return result;
}

const DANGEROUS_SVG_TAGS = [
  "script",
  "iframe",
  "object",
  "embed",
  "link",
  "meta",
  "base",
  "form",
  "input",
  "button",
  "textarea",
  "select",
  "option",
  "audio",
  "video",
  "source",
  "track",
  "frame",
  "frameset",
  "applet",
];

const DANGEROUS_URL_RE = /^(javascript|vbscript|data\s*:\s*text\/html)/i;
const DANGEROUS_CSS_RE = /javascript\s*:|expression\s*\(/i;

export function sanitizeMermaidSvg(svgHtml: string): string {
  if (typeof window === "undefined" || !svgHtml) return "";

  try {
    const doc = new DOMParser().parseFromString(svgHtml, "text/html");
    const svgEl = doc.querySelector("svg");
    if (!svgEl) return "";

    doc
      .querySelectorAll(DANGEROUS_SVG_TAGS.join(","))
      .forEach((el) => el.remove());

    doc.querySelectorAll("style").forEach((style) => {
      if (DANGEROUS_CSS_RE.test(style.textContent ?? "")) style.remove();
    });

    const elements = [svgEl, ...Array.from(svgEl.querySelectorAll("*"))];
    for (const el of elements) {
      for (const attr of Array.from(el.attributes)) {
        const name = attr.name.toLowerCase();
        const value = attr.value.trim();

        if (name.startsWith("on") || name === "srcdoc") {
          el.removeAttribute(attr.name);
          continue;
        }
        if (
          (name === "href" || name === "xlink:href" || name === "src") &&
          DANGEROUS_URL_RE.test(value)
        ) {
          el.removeAttribute(attr.name);
        }
      }
    }

    return svgEl.outerHTML;
  } catch {
    return "";
  }
}
