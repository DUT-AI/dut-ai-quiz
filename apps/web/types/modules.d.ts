declare module "rehype-katex" {
  import type { Plugin } from "unified";
  const rehypeKatex: Plugin<[Record<string, unknown>?]>;
  export default rehypeKatex;
}
