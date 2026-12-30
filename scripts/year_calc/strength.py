"""Exact Power and real grid combat evaluation via sim_port/rust/target/release/strength.exe."""
import os, subprocess, threading
from .tables import M, STELLATIE, season_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXE = os.path.join(ROOT, "sim_port", "rust", "target", "release", "strength.exe")
# Order strength.exe's `P2` / `C` commands expect; the class levels are worked out from the prayers (classes.rs)
P2_CORE = [
    "rank", "level", "gear", "skill", "relic",
    "pet", "affinity", "class", "astral", "library", "gem", "dish",
]
TREE_LADDERS = ["pet_tree_0", "pet_tree_1", "pet_tree_2"]
# 99902..99904: a relic of one colour bought from the Mysterious Merchant, counted as a badge that draws just that
BADGE_LADDERS = ["badge_301", "badge_302", "badge_303", "badge_304", "badge_311", "badge_99902", "badge_99903", "badge_99904"]
BOUGHT_LADDERS = ["voucher", "pet_copy"]       # Skill Shard Vouchers put to use and Legendary Fantomons bought
ANSWERED = {"B", "G", "H", "P", "P2", "P2S", "PP", "C", "W"}      # the commands strength.rs writes a line for
_MAPS = [int(d["map"]) for d in M["gear_sources"]["dungeons"]]
DUNGEON_LADDERS = [f"dungeon_{m + 100 * _MAPS[:i].count(m)}" for i, m in enumerate(_MAPS)]      # runs made in each tier (map + 100 x tier)
SEASONS = season_bounds()
SEASON_KEYS = ["level", "gear", "skill", "relic", "pet"]                # the order of the engine's `S:` word
SEASON_LADDERS = [f"season {n} {k}" for n in SEASONS for k in SEASON_KEYS]
REFINE_LADDERS = [f"season {n} refine" for n in SEASONS]     # Refinement rolls on the running season's gear (`F:` word)
LADDERS = P2_CORE + ["prayer", "pet_gacha"] + BOUGHT_LADDERS + TREE_LADDERS + DUNGEON_LADDERS + BADGE_LADDERS + SEASON_LADDERS + REFINE_LADDERS
MAX_PULLS = 60000


def guild_days(members, last):
    """The guild at the end of each day from 1 to `last` (guild.rs): hall, shop and library level, glyph levels studied."""
    got = subprocess.run([EXE], input=f"G {members} {last}\n.\n", capture_output=True, text=True, check=True).stdout
    return [dict(zip(("hall", "shop", "library", "glyphs"), map(int, d.split(":")))) for d in got.split()]


class Strength:
    def __init__(self, maps, objective="cp", class_line="Shushi", class_start="-@0", tutors=None):
        """`maps`: [(map id, regions done before it is entered)]; `objective`: 'cp' or 'combat' (sqrt(EHP*DPS))."""
        if not os.path.exists(EXE):
            raise SystemExit("build first: cargo build --release --bin strength  (in sim_port/rust)")
        self.maps = maps
        self.objective = objective
        self.class_line = class_line
        self.class_start, self.tutors = class_start, tutors or {}
        self.p = subprocess.Popen([EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.ask([f"O {self.objective}", f"K {self.class_line}"])
        self.badges = [(int(a), float(b)) for a, b in (w.split(":") for w in self.ask(["B"])[0].split())]
        self.prefix, self.at, self.hmemo, self.memo = None, None, {}, {}
        self.twins, self.same = [], None        # more engines with the same account, for fights side by side (`side_by_side`)
        self.came_by = {}               # state: (the state before it, rank, level, (maps, pulls))
        self.reset()

    def close(self):
        for x in self.twins:
            x.close()
        try:
            self.p.stdin.close()
            self.p.terminate()
        except Exception:
            pass

    def side_by_side(self, work, count):
        """[f(engine) for f in work], on up to `count` engines at once. Every engine starts from this one's relics (`prefix`); its
        own numbers for relic states mean nothing to another engine."""
        count = max(1, min(count, len(work)))
        while len(self.twins) < count:
            self.twins.append(Strength(self.maps, self.objective, self.class_line, self.class_start, self.tutors))
        trail, out, todo, broke = self.trail(), [None] * len(work), iter(range(len(work))), []
        lock = threading.Lock()

        def run(x):
            try:
                if x.same != trail:
                    x.prefix = None
                    x.reset()
                    for rank, level, maps, pulls in trail:
                        key = (maps, *pulls)
                        k = (x.held, rank, level, key)
                        if k not in x.hmemo:
                            back = [] if x.at == x.held else ["J" if x.held is None else f"J {x.held}"]
                            x.hmemo[k] = x.at = int(x.ask(back + [f"H {rank} {level} {maps} {' '.join(map(str, pulls))}"])[0])
                            x.came_by[x.at] = k
                        x.held, x.key = x.hmemo[k], key
                    x.prefix, x.same = (x.held, x.key) if trail else None, trail
                while not broke:
                    with lock:
                        n = next(todo, None)
                    if n is None:
                        return
                    out[n] = work[n](x)
            except BaseException as e:
                broke.append(e)

        jobs = [threading.Thread(target=run, args=(x,)) for x in self.twins[:count]]
        for j in jobs:
            j.start()
        for j in jobs:
            j.join()
        if broke:
            raise broke[0]
        return out

    def ask(self, lines):
        out = []
        for i in range(0, len(lines), 4096):
            part = lines[i:i + 4096]
            self.p.stdin.write("\n".join(part) + "\n.\n")
            self.p.stdin.flush()
            out += [self.p.stdout.readline().strip() for w in part if w.split(None, 1)[0] in ANSWERED]
            if out and not out[-1]:          # an empty answer: the engine is gone
                raise RuntimeError(f"the strength engine ended with code {self.p.wait(10):#x} within {len(part)} questions, the last: {part[-1][:300]}")
        return out

    def reset(self):
        """Start over: with no relics, or with those of the state a plan goes on from (`prefix`). What was asked stays known."""
        self.held, self.key = self.prefix if self.prefix else (None, None)

    def _badge_pulls(self, lv, came):
        if any(f"badge_{i}" in lv for i, _ in self.badges):
            # Each step of badge_<i> represents 1 pull of 10 badges (cost = 10); strength.exe H expects pull counts
            return [min(int(lv.get(f"badge_{i}", 0)), MAX_PULLS) for i, _per in self.badges]
        return [min(int(came.get(i, 0.0) / per), MAX_PULLS) for i, per in self.badges]

    def _maps_str(self, lv):
        return ",".join(str(m) for m, k in self.maps if lv.get("region", 0) > k) or "0"

    def relics(self, lv, came):
        maps = self._maps_str(lv)
        pulls = self._badge_pulls(lv, came)
        key = (maps, *pulls)
        if key != self.key:
            k = (self.held, lv["rank"], lv["level"], key)
            if k not in self.hmemo:
                back = [] if self.at == self.held else ["J" if self.held is None else f"J {self.held}"]
                self.hmemo[k] = int(self.ask(back + [f"H {lv['rank']} {lv['level']} {maps} {' '.join(map(str, pulls))}"])[0])
                self.at = self.hmemo[k]
                self.came_by[self.at] = k
            self.held, self.key = self.hmemo[k], key
        return self.held

    def trail(self):
        """The draws that led to the state a plan goes on from, oldest first: (rank, level, maps, pulls)."""
        out, at = [], self.prefix[0] if self.prefix else None
        while at is not None:
            at, rank, level, (maps, *pulls) = self.came_by[at]
            out.append((rank, level, maps, pulls))
        return out[::-1]

    def _p2_args(self, h, lv, came):
        if "prayer" in lv:
            prayers = int(lv.get("prayer", 0)) * 10
        else:
            prayers = int(came.get(STELLATIE, 0.0) // 10 * 10)
        words = [self._classes(lv, came, prayers) if k == "class" else str(int(lv.get(k, 0))) for k in P2_CORE]
        return f"{h} {prayers} " + " ".join(words)

    def _classes(self, lv, came, prayers):
        """The class levels at the start and the prayers made when each next class's tutor came in reach."""
        def at(i):
            if i not in self.tutors or lv.get("region", 0) < self.tutors[i]:
                return "-"
            return str(int(came.get(f"TUTOR_{i}", prayers)))        # reached today: nothing drawn for it yet
        return f"{self.class_start};" + ",".join(at(i) for i in range(1, max(self.tutors, default=0) + 1)) + f";{int(came.get('COUNT_premium', 0.0))}"

    def _tree_args(self, lv, came):
        runs = ",".join(f"{k.split('_')[1]}:{int(lv[k])}" for k in DUNGEON_LADDERS if k in lv)
        return " ".join(str(int(lv.get(k, 0))) for k in TREE_LADDERS) + (" " + runs if runs else "")

    def _season_args(self, lv, day):
        """The Season Levels held on that day, which end with their season, and the player's own at the end of each past one."""
        now = next((n for n, (a, b) in SEASONS.items() if a <= day <= b), None)
        held = [int(lv.get(f"season {now} {k}", 0)) for k in SEASON_KEYS] if now is not None else []
        past = [int(lv.get(f"season {n} level", 0)) for n in sorted(SEASONS) if SEASONS[n][1] < day]
        held = (held or [0] * len(SEASON_KEYS)) + past
        rolls = int(lv.get(f"season {now} refine", 0)) if now is not None else 0
        return (" S:" + ",".join(map(str, held)) if any(held) else "") + (f" F:{rolls}" if rolls else "")

    def _bought_args(self, lv, came):
        """Skill Shard Vouchers (item 4) had so far (`V:`), Legendary Fantomons bought (`L:`) and the affection commissions paid
        so far, by island, in 500 points (`A:`)."""
        v = int(lv["voucher"] if "voucher" in lv else came.get(4, 0.0))
        p = int(lv.get("pet_copy", 0))
        a = [(m, int(came.get(f"COMM_{m}", 0.0) / 500.0)) for m, _k in self.maps]
        a = ",".join(f"{m}={n}" for m, n in a if n)
        return (f" V:{v}" if v else "") + (f" L:{p}" if p else "") + (f" A:{a}" if a else "")

    def line(self, h, lv, came, day=0):
        pet_gacha = int(lv.get("pet_gacha", 0)) * 10
        cmd = "P2S" if self.objective == "combat" else "P2"
        return f"{cmd} {self._p2_args(h, lv, came)} {pet_gacha} {int(day)} {self._tree_args(lv, came)}{self._season_args(lv, day)}{self._bought_args(lv, came)}"

    def power(self, lv, came, day=0):
        q = self.line(self.relics(lv, came), lv, came, day=day)
        if q not in self.memo:
            self.memo[q] = float(self.ask([q])[0])
        return self.memo[q]

    def wins(self, lv, came, sid, mlevel, msub, rcmd, server_day):
        """Is this fight won in at least half of the tries? Without working out what a lost one needs (`combat`), so much quicker."""
        return float(self.ask([self._fight_line("W", lv, came, sid, mlevel, msub, rcmd, -int(server_day))])[0].split()[1]) >= 0.5

    def combat(self, lv, came, sid, mlevel, msub, rcmd, server_day, duel=True):
        """Return (power, ehp, dps, win_rate, req_mult, pvp_win) from the unified grid combat engine."""
        q = self._fight_line("C", lv, came, sid, mlevel, msub, rcmd, int(server_day) if duel else -int(server_day))
        return tuple(float(x) for x in self.ask([q])[0].split())

    def _fight_line(self, cmd, lv, came, sid, mlevel, msub, rcmd, day):
        """`day` below zero: that day without the duel."""
        h = self.relics(lv, came)
        pet_gacha = int(lv.get("pet_gacha", 0)) * 10
        return f"{cmd} {self._p2_args(h, lv, came)} {int(sid)} {float(mlevel):.1f} {msub} {float(rcmd):.1f} {day} {pet_gacha} {self._tree_args(lv, came)}{self._season_args(lv, abs(day))}{self._bought_args(lv, came)}"

    def gains(self, calc, ref, days, span, early=None, active_blocks=None):
        """Per period: (Power of the reference, [(ladder, block, what the block adds, share reference has)])."""
        self.reset()
        p2_ladders = [name for name in (P2_CORE + ["prayer", "pet_gacha"] + BOUGHT_LADDERS + TREE_LADDERS + DUNGEON_LADDERS + SEASON_LADDERS + REFINE_LADDERS) if name in calc.ladders]
        badge_ladders = [name for name in BADGE_LADDERS if name in calc.ladders]
        active_span = {}
        ask = []
        for ti, d in enumerate(days):
            lv, came = ref[d]["levels"], ref[d]["passive"]
            h = self.relics(lv, came)
            ask.append(self.line(h, lv, came, day=d))
            for name in p2_ladders:
                lad = calc.ladders[name]
                if (lad.season_end and d > lad.season_end) or (lad.season_start and d < lad.season_start):
                    blks = []
                elif active_blocks is not None and name in active_blocks:
                    blks = [(k, a, b) for k, (a, b) in enumerate(span[name]) if active_blocks[name][k][ti] >= 0]
                elif early is not None and name in early:
                    blks = [(k, a, b) for k, (a, b) in enumerate(span[name]) if early[name][b] <= d]
                else:
                    blks = [(k, a, b) for k, (a, b) in enumerate(span[name])]
                active_span[ti, name] = blks
                if blks:
                    pts = [lad.start] + [b for _, _, b in blks]
                    for e in pts:
                        ask.append(self.line(h, {**lv, name: e}, came, day=d))
        # Deduplicate identical P2 lines in deterministic order before calling strength.exe
        unique_cmds = list(dict.fromkeys(ask))
        ans_list = [float(x) for x in self.ask(unique_cmds)]
        ans_map = dict(zip(unique_cmds, ans_list))
        self.memo.update(ans_map)
        got = iter(ans_map[q] for q in ask)
        out = []
        for ti, d in enumerate(days):
            lv, p0, terms = ref[d]["levels"], next(got), []
            for name in p2_ladders:
                blks = active_span[ti, name]
                if not blks:
                    continue
                v = [next(got) for _ in range(len(blks) + 1)]
                for j, (k, a, b) in enumerate(blks):
                    terms.append((name, k, max(v[j + 1] - v[j], 0.0), min(max((lv.get(name, 0) - a) / (b - a), 0.0), 1.0)))
            out.append((p0, terms))

        # Measure badge ladders cleanly on representative monotonic pulls (fresh H session per badge probe group)
        if badge_ladders:
            badge_cache = {}
            for ti, d in enumerate(days):
                lv, came = ref[d]["levels"], ref[d]["passive"]
                maps = self._maps_str(lv)
                base_pulls = self._badge_pulls(lv, came)
                for b_name in badge_ladders:
                    bid = int(b_name.split("_")[1])
                    bi = next((idx for idx, (id_, _) in enumerate(self.badges) if id_ == bid), None)
                    if bi is None:
                        continue
                    blocks = span[b_name]
                    if active_blocks is not None and b_name in active_blocks:
                        active_ks = [k for k in range(len(blocks)) if active_blocks[b_name][k][ti] >= 0]
                        if not active_ks:
                            continue
                        max_k = min(max(active_ks) + 1, len(blocks) - 1)
                    else:
                        max_k = len(blocks) - 1
                    pts = [calc.ladders[b_name].start] + [b for _, b in blocks[:max_k + 1]]
                    max_pt = pts[-1]
                    ref_v = int(lv.get(b_name, 0))
                    cache_key = (lv["rank"], lv["level"], maps, tuple(base_pulls), bi, max_pt)
                    if cache_key in badge_cache:
                        probe_pts, vals = badge_cache[cache_key]
                    else:
                        # Reset H state so pulls[bi] increases monotonically from 0 -> max_pt
                        self.reset()
                        probe_pts = sorted(
                            {0, 10, 50, 150, 400, 1000, max_pt}
                            | {ref_v + k for k in (0, 50, 150, 400, 1000, 3000, 10000)}
                        )
                        probe_pts = [p for p in probe_pts if p <= max_pt]
                        if max_pt not in probe_pts:
                            probe_pts.append(max_pt)
                        cmds = ["J" if self.held is None else f"J {self.held}"]
                        for pv in probe_pts:
                            pulls = list(base_pulls)
                            pulls[bi] = min(pv, MAX_PULLS)
                            cmds.append(f"H {lv['rank']} {lv['level']} {maps} {' '.join(map(str, pulls))}")
                        hs = self.ask(cmds)
                        self.at = -1
                        p_cmds = [self.line(int(h_i), lv, came, day=d) for h_i in hs]
                        vals = [float(x) for x in self.ask(p_cmds)]
                        badge_cache[cache_key] = (probe_pts, vals)
                    # Interpolate value at each block endpoint
                    def interp_val(x):
                        if x <= probe_pts[0]:
                            return vals[0]
                        if x >= probe_pts[-1]:
                            return vals[-1]
                        for j in range(1, len(probe_pts)):
                            if x <= probe_pts[j]:
                                f = (x - probe_pts[j - 1]) / max(probe_pts[j] - probe_pts[j - 1], 1)
                                return vals[j - 1] + f * (vals[j] - vals[j - 1])
                        return vals[-1]
                    p_list = [interp_val(pt) for pt in pts]
                    for k, (a, b) in enumerate(blocks[:max_k + 1]):
                        if active_blocks is not None and b_name in active_blocks and active_blocks[b_name][k][ti] < 0:
                            continue
                        out[ti][1].append((b_name, k, max(p_list[k + 1] - p_list[k], 0.0), min(max((ref_v - a) / (b - a), 0.0), 1.0)))
        return out
