// Reusable N-slot lineup/loadout banner (Pets 4-slot group, Techniques 4-slot bar, Gear 4pc set).
import { el } from "./dom.ts";

export interface LineupSlot {
  label: string;
  title: string;
  note?: string;
  quality?: string;
}

export function lineupGrid(slots: readonly LineupSlot[]): HTMLElement {
  return el(
    "div",
    { className: "ds-lineup" },
    ...slots.map((s) =>
      el(
        "div",
        { className: `ds-lineup-slot${s.quality ? ` ds-q-${s.quality}` : ""}` },
        el("div", { className: "ds-lineup-label", textContent: s.label }),
        el("div", { className: "ds-lineup-title", textContent: s.title }),
        s.note ? el("div", { className: "ds-lineup-note", textContent: s.note }) : "",
      ),
    ),
  );
}
