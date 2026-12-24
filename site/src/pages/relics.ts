// The relic page inside the shell: web/view.js, with marks and stats kept in the shared profile.
import { startPage } from "../../../web/view.js";
import type { Bundle } from "../data.ts";
import type { ProfileStore } from "../profile/store.ts";
import RelicWorker from "../relic.worker.ts?worker";

export function relicPage(data: Bundle, profile: ProfileStore) {
  const store = {
    relics: () => profile.get().relics,
    setRelics: (relics: Record<string, number>) => profile.update(p => { p.relics = relics; }),
    stats: () => ({ ...profile.get().stats }),
    setStats: (stats: Record<string, number>) => profile.update(p => { p.stats = stats; }),
    island: () => profile.context().island,
    setIsland: (island: number) => profile.setContext({ island }),
  };
  return startPage(data as any, (() => new RelicWorker()) as any, store);
}
