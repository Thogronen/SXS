// Reusable S / A / B / C / ? tier board wrapping entityCard.
import { el } from "./dom.ts";
import { emptyState } from "./emptyState.ts";
import { entityCard, type EntityCardHandlers, type EntityCardItem } from "./entityCard.ts";

export interface TierBoardEntry extends EntityCardItem {
  tier: string;
}

const DEFAULT_TIERS = ["SSS", "SS", "S", "A", "B", "C", "D", "?"] as const;

export function tierBoard(
  items: readonly TierBoardEntry[],
  handlers: EntityCardHandlers = {},
  tierOrder: readonly string[] = DEFAULT_TIERS,
  emptyMessage = "No items match the current filters.",
): HTMLElement {
  if (!items.length) return emptyState(emptyMessage);

  const board = el("div", { className: "ds-tier-board" });
  for (const tier of tierOrder) {
    const group = items.filter((i) => i.tier === tier);
    if (!group.length) continue;

    const badge = el("div", { className: "ds-tier-badge", textContent: tier });
    if (tier !== "?") badge.style.setProperty("--tier-color", `var(--${tier})`);

    const cards = el(
      "div",
      { className: "ds-tier-cards" },
      ...group.map((item) => entityCard(item, handlers)),
    );
    board.append(el("div", { className: "ds-tier-row" }, badge, cards));
  }
  return board;
}
