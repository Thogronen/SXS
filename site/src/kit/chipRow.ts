// Reusable accessible pill-button group (horizontal scroll on phones).
import { el } from "./dom.ts";

export interface ChipOption<T extends string | number> {
  value: T;
  label: string;
  sub?: string;
  title?: string;
}

export function chipRow<T extends string | number>(
  options: readonly ChipOption<T>[],
  active: T | ((val: T) => boolean),
  onSelect: (val: T) => void,
): HTMLElement {
  const isSelected = typeof active === "function" ? active : (v: T) => v === active;
  return el(
    "div",
    { className: "ds-chips" },
    ...options.map((opt) => {
      const btn = el(
        "button",
        {
          type: "button",
          className: "ds-chip",
          title: opt.title ?? "",
          onclick: () => onSelect(opt.value),
        },
        opt.label,
      );
      btn.setAttribute("aria-pressed", String(isSelected(opt.value)));
      if (opt.sub) {
        btn.append(el("span", { className: "ds-chip-sub", textContent: opt.sub }));
      }
      return btn;
    }),
  );
}
