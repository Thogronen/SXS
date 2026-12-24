// Shared Context Bar builder: stacks labeled chipRow rows (Island / Class / Mode / Owned).
import { chipRow, type ChipOption } from "./chipRow.ts";
import { el } from "./dom.ts";

export interface ContextBarRow<T extends string | number = string> {
  label: string;
  options: readonly ChipOption<T>[];
  active: T | ((val: T) => boolean);
  onSelect: (val: T) => void;
}

export function contextBar(rows: readonly ContextBarRow<any>[]): HTMLElement {
  return el(
    "div",
    { className: "ds-context" },
    ...rows.map((row) =>
      el(
        "div",
        { className: "ds-context-row" },
        el("span", { className: "ds-context-label", textContent: row.label }),
        chipRow(row.options, row.active, row.onSelect),
      ),
    ),
  );
}
