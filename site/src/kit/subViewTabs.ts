// Reusable horizontal sub-view tab bar (e.g. Pets' 2 views, Classes' views).
import { el } from "./dom.ts";

export interface SubTabOption<T extends string> {
  value: T;
  label: string;
}

export function subViewTabs<T extends string>(
  tabs: readonly SubTabOption<T>[],
  active: T,
  onSelect: (val: T) => void,
): HTMLElement {
  return el(
    "div",
    { className: "ds-subtabs" },
    ...tabs.map((t) => {
      const btn = el("button", {
        type: "button",
        textContent: t.label,
        onclick: () => onSelect(t.value),
      });
      btn.setAttribute("aria-pressed", String(t.value === active));
      return btn;
    }),
  );
}
