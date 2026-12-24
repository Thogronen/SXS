// Responsive numeric data table wrapper with horizontal scroll on mobile.
import { el } from "./dom.ts";

export interface TableColumn {
  label: string;
  numeric?: boolean;
}

export function dataTable(
  columns: readonly TableColumn[],
  rows: readonly (readonly (Node | string)[])[],
): HTMLElement {
  const thead = el(
    "thead",
    {},
    el(
      "tr",
      {},
      ...columns.map((c) => el("th", { className: c.numeric ? "n" : "", textContent: c.label })),
    ),
  );
  const tbody = el(
    "tbody",
    {},
    ...rows.map((row) =>
      el(
        "tr",
        {},
        ...row.map((cell, i) => el("td", { className: columns[i]?.numeric ? "n" : "" }, cell)),
      ),
    ),
  );
  return el("div", { className: "ds-table-wrap" }, el("table", { className: "ds-table" }, thead, tbody));
}
