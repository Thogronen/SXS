// Compact inline badge/pill for status, unlock gate, tier, or count.
import { el } from "./dom.ts";

export type PillTone = "default" | "tier" | "ok" | "warn";

export function infoPill(text: string, tone: PillTone = "default"): HTMLElement {
  const cls = tone === "default" ? "ds-pill" : `ds-pill ds-pill-${tone}`;
  return el("span", { className: cls, textContent: text });
}
