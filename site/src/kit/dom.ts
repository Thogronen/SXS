// Small shared helpers for pages.

export function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Partial<HTMLElementTagNameMap[K]> = {},
  ...kids: (Node | string)[]): HTMLElementTagNameMap[K] {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...kids);
  return n;
}

/** How sure a figure is, as in notes/facts.md: from the game's tables, measured by a player, or assumed. */
export const SURE = { T: "from the game's tables", M: "measured or entered by a player", A: "assumed or modelled, not checked" };

export const mark = (s: keyof typeof SURE) => el("abbr", { className: `sure sure-${s}`, textContent: s, title: SURE[s] });
