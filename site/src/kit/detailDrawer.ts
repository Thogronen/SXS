// Expandable detail drawer shown beneath a tier board or list.
import { el } from "./dom.ts";

export interface DetailDrawerOptions {
  title: string;
  right?: Node | string;
}

export function detailDrawer(opts: DetailDrawerOptions, ...body: (Node | string)[]): HTMLElement {
  const head = el(
    "div",
    { className: "ds-drawer-head" },
    el("div", { className: "ds-drawer-title", textContent: opts.title }),
  );
  if (opts.right) head.append(opts.right);
  return el("div", { className: "ds-drawer" }, head, el("div", { className: "ds-drawer-body" }, ...body));
}
