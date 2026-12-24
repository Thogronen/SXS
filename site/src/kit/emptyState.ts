// Clean empty/fallback state when filters match zero items.
import { el } from "./dom.ts";

export function emptyState(message: string): HTMLElement {
  return el("div", { className: "ds-empty", textContent: message });
}
