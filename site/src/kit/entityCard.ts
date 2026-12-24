// Reusable entity card for tier boards (Pets, Relics, Gear, Skills).
import { el } from "./dom.ts";

export interface EntityCardItem {
  id: string;
  name: string;
  quality?: string;
  icon?: string;
  owned?: boolean;
  selected?: boolean;
  metaLines: string[];
  tag?: string;
  title?: string;
}

export interface EntityCardHandlers {
  onClick?: (id: string) => void;
  onToggleOwned?: (id: string) => void;
}

export function entityCard(item: EntityCardItem, handlers: EntityCardHandlers = {}): HTMLElement {
  const classes = ["ds-card"];
  if (item.quality) classes.push(`ds-q-${item.quality}`);
  if (item.owned) classes.push("ds-owned");
  if (item.selected) classes.push("ds-selected");

  const btn = el("button", {
    type: "button",
    className: classes.join(" "),
    title: item.title ?? "",
    onclick: () => handlers.onClick?.(item.id),
  });

  if (handlers.onToggleOwned) {
    btn.oncontextmenu = (e) => {
      e.preventDefault();
      handlers.onToggleOwned?.(item.id);
    };
  }

  const top = el(
    "div",
    { className: "ds-card-top" },
    el("span", { className: "ds-card-name", textContent: item.name }),
    el("span", { className: "ds-card-own", textContent: item.owned ? "✓" : "" }),
  );
  btn.append(top);

  const metaWrap = el("div", { className: "ds-card-meta" });
  for (const line of item.metaLines) {
    metaWrap.append(el("div", { textContent: line }));
  }

  if (item.icon) {
    btn.append(
      el(
        "div",
        { className: "ds-card-row" },
        el("img", { className: "ds-card-icon", src: item.icon, alt: item.name, loading: "lazy" }),
        metaWrap,
      ),
    );
  } else {
    btn.append(metaWrap);
  }

  if (item.tag) {
    btn.append(el("span", { className: "ds-card-tag", textContent: item.tag }));
  }

  return btn;
}
