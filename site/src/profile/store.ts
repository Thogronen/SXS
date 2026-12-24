// Keeps the profile in browser storage and tells pages when it changes.
import { emptyProfile, formatProfile, parseProfile, type Context, type Profile } from "./schema.ts";

const KEY = "sxs-profile";

export type Storage = Pick<globalThis.Storage, "getItem" | "setItem">;

export class ProfileStore {
  static key = KEY;
  private storage: Storage | null;
  private profile: Profile;
  private listeners: (() => void)[] = [];
  /** Set when the saved profile could not be read or written; shown to the player. */
  problem = "";

  constructor(storage: Storage | null) {
    this.storage = storage;
    this.profile = this.load();
  }

  private load(): Profile {
    let saved: string | null = null;
    try {
      saved = this.storage?.getItem(KEY) ?? null;
      return saved ? parseProfile(saved) : emptyProfile();
    } catch (e) {
      // keep what could not be read, so it is not lost when a new profile is saved over it
      try { if (saved) this.storage?.setItem(KEY + "-unreadable", saved); } catch { /* storage full or blocked */ }
      this.problem = `The saved profile could not be read. ${(e as Error).message}`;
      return emptyProfile();
    }
  }

  /** The current profile. Change it through update() or replace(). */
  get(): Profile { return this.profile; }

  update(change: (p: Profile) => void): void {
    const next = structuredClone(this.profile);
    change(next);
    this.replace(next);
  }

  replace(next: Profile): void {
    this.profile = next;
    try {
      if (!this.storage) throw new Error("no storage");
      this.storage.setItem(KEY, formatProfile(next));
      this.problem = "";
    } catch {
      this.problem = "This browser is not keeping your profile (storage is blocked or full). Export it to keep it.";
    }
    this.notify();
  }

  /** The shared Island / Class / Mode setup. */
  context(): Readonly<Context> { return this.profile.context; }

  /** Change part of the shared setup; undefined clears a field. Saves and tells pages only when something changed. */
  setContext(change: Partial<Context>): void {
    const next: Context = { ...this.profile.context };
    for (const [k, v] of Object.entries(change) as [keyof Context, unknown][])
      v === undefined ? delete next[k] : (next as Record<string, unknown>)[k] = v;
    if (JSON.stringify(next) === JSON.stringify(this.profile.context)) return;
    this.update(p => { p.context = next; });
  }

  /** Another tab saved the profile. */
  reread(): void {
    this.profile = this.load();
    this.notify();
  }

  subscribe(listener: () => void): void { this.listeners.push(listener); }
  private notify(): void { this.listeners.forEach(l => l()); }
}
