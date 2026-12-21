import { describe, expect, it } from "vitest";
import {
  sanitizeCodeHtml,
  sanitizeMermaidSvg,
} from "../../../features/lessons/utils/sanitize-html";

describe("sanitizeCodeHtml", () => {
  it("giữ nguyên span highlight của highlight.js", () => {
    const html = `<span class="hljs-keyword">const</span> x = 1;`;
    expect(sanitizeCodeHtml(html)).toBe(html);
  });

  it("escape thẻ lạ và script", () => {
    const dirty = `<span class="hljs-keyword">const</span><img src=x onerror=alert(1)><script>alert(1)</script>`;
    const clean = sanitizeCodeHtml(dirty);
    expect(clean).not.toContain("<img");
    expect(clean).not.toContain("<script>");
    expect(clean).toContain(`<span class="hljs-keyword">`);
    expect(clean).toContain("&lt;img");
  });

  it("không cho attribute lạ trong span", () => {
    const dirty = `<span class="x" onclick="alert(1)">a</span>`;
    const clean = sanitizeCodeHtml(dirty);
    expect(clean).not.toContain("onclick=\"alert(1)\"><");
    expect(clean).toContain("&lt;span");
  });
});

describe("sanitizeMermaidSvg", () => {
  it("loại script/event handler/javascript URL nhưng giữ style và foreignObject", () => {
    const dirty = `<svg onload="alert(1)"><script>alert(1)</script><style>.a{color:red}</style><g><foreignObject overflow="visible"><div style="color:red" onclick="alert(1)"><span>Label</span></div></foreignObject></g><a href="javascript:alert(1)"><text>x</text></a><path d="M0 0L1 1" style="stroke:red"/></svg>`;
    const clean = sanitizeMermaidSvg(dirty);

    expect(clean).not.toContain("<script");
    expect(clean).not.toContain("onload");
    expect(clean).not.toContain("onclick");
    expect(clean).not.toContain("javascript:");
    expect(clean).toContain("<style>");
    expect(clean).toContain("<foreignObject");
    expect(clean).toContain("Label");
    expect(clean).toContain(`style="stroke:red"`);
  });

  it("loại style chứa javascript:/expression", () => {
    const dirty = `<svg><style>body{background:url(javascript:alert(1))}</style><text>ok</text></svg>`;
    const clean = sanitizeMermaidSvg(dirty);
    expect(clean).not.toContain("<style>");
    expect(clean).toContain("ok");
  });

  it("rỗng hoặc không có svg trả về chuỗi rỗng", () => {
    expect(sanitizeMermaidSvg("")).toBe("");
    expect(sanitizeMermaidSvg("<div>no svg</div>")).toBe("");
  });
});
