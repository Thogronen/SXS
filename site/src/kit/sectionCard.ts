// Standard card section wrapper with title, subtitle, and optional T/M/A certainty marks.
import { el, mark, type SURE } from "./dom.ts";

export interface SectionOptions {
  title: string;
  subtitle?: string;
  marks?: readonly (keyof typeof SURE)[];
  right?: Node | string;
}

export function sectionCard(opts: SectionOptions, ...body: (Node | string)[]): HTMLElement {
  const heading = el("h2", {}, opts.title);
  if (opts.marks) {
    // only assumed figures are marked; where a value comes from is not shown
    for (const m of opts.marks) if (m === "A") heading.append(" ", mark(m));
  }
  const head = el("div", { className: "ds-section-head" }, heading);
  if (opts.subtitle) {
    head.append(el("span", { className: "ds-section-sub", textContent: opts.subtitle }));
  }
  if (opts.right) {
    head.append(opts.right);
  }
  return el("section", { className: "ds-section" }, head, el("div", { className: "ds-section-body" }, ...body));
}
