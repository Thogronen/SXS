"""The frame of the year calculator: ladders (costs, gains, gates), income, uses, resetting caps,
season-resetting ladders, and exact LP dual shadow prices.

Everything is declared by the files in systems/; solve() decides when each step is taken,
play() carries the plan out day by day in whole levels with what has really arrived.
"""
from collections import defaultdict
from dataclasses import dataclass, field
import math
import sys
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, vstack
from .tables import PACT

try:
    import highspy
    _HAS_HIGHSPY = True
except ImportError:
    highspy = None
    _HAS_HIGHSPY = False


def _solve_lp(c, A_ub, b_ub, lower, upper, prev_basis=None):
    """Solve min c^T x s.t. A_ub x <= b_ub, lower <= x <= upper with HiGHS' interior point method. The answer only starts
    the search (search.py), so it is not walked to a corner: that is what took most of the time.
    Returns (x, row_marginals, new_basis, message).
    """
    if _HAS_HIGHSPY:
        n_rows, n_cols = A_ub.shape
        h = highspy.Highs()
        h.silent()
        h.setOptionValue("threads", 2)
        h.setOptionValue("solver", "ipm")
        h.setOptionValue("run_crossover", "off")
        lp = highspy.HighsLp()
        lp.num_col_, lp.num_row_ = n_cols, n_rows
        lp.col_cost_ = np.ascontiguousarray(c, dtype=np.float64)
        lp.col_lower_ = np.ascontiguousarray(lower, dtype=np.float64)
        lp.col_upper_ = np.ascontiguousarray(upper, dtype=np.float64)
        lp.row_lower_ = np.full(n_rows, -highspy.kHighsInf, dtype=np.float64)
        lp.row_upper_ = np.ascontiguousarray(b_ub, dtype=np.float64)
        csc = A_ub.tocsc()
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
        lp.a_matrix_.start_ = np.ascontiguousarray(csc.indptr, dtype=np.int32)
        lp.a_matrix_.index_ = np.ascontiguousarray(csc.indices, dtype=np.int32)
        lp.a_matrix_.value_ = np.ascontiguousarray(csc.data, dtype=np.float64)
        if h.passModel(lp) != highspy.HighsStatus.kError:
            h.run()
            sol = h.getSolution()
            x = np.array(sol.col_value, dtype=np.float64)
            if x.size == n_cols and h.getModelStatus() in (highspy.HighsModelStatus.kOptimal, highspy.HighsModelStatus.kUnknown):
                return x, np.array(sol.row_dual, dtype=np.float64), None, h.modelStatusToString(h.getModelStatus())

    res = linprog(-(-c), A_ub=A_ub, b_ub=b_ub, bounds=np.c_[lower, upper], method="highs-ds")
    marg = res.ineqlin.marginals if getattr(res, "ineqlin", None) is not None and res.ineqlin.marginals is not None else None
    return res.x, marg, None, res.message


STEP = 4            # days between two dates of the solver (`grid`)
BED_HOURS = 26      # idle hours a day: 24 and the free 2 hour speed-up (TbFastHangUpInfo)


@dataclass
class Step:
    """One level of a ladder. All amounts are {item: number}."""
    cost: dict = field(default_factory=dict)    # paid once
    gives: dict = field(default_factory=dict)   # comes in once
    flow: dict = field(default_factory=dict)    # comes in every day from then on
    needs: list = field(default_factory=list)   # gates: [(ladder, level)]
    day: int = 1                                # gate: server day
    power: float = 0.0                          # gate: Power of the account


@dataclass
class Ladder:
    name: str
    start: int                  # level held at the start
    steps: list                 # steps[i] takes level i to i + 1
    block: object = 1           # solver block size (int or f(level)); play() uses single levels
    free: bool = False          # nothing to decide: taken as soon as it can be
    within: str = ""            # never above this ladder's level (same blocks)
    strength: bool = False      # the level changes Power
    factor: object = None       # f(levels) -> multiplier on every flow of this ladder
    season_start: int = 0       # if > 0, active only during [season_start, season_end]
    season_end: int = 0         # if > 0, resets after this server day (0 Power after)
    slots: int = 1              # pieces or slots that hold a level of their own: after `by_slot` a step is one of them, one level up
    paid: object = None         # per step, how many of the slots still have to pay for it (an account whose slots differ)

    def ends(self):
        size = self.block if callable(self.block) else lambda e: self.block
        return [e for e in range(self.start + 1, len(self.steps) + 1) if e % size(e) == 0 or e == len(self.steps)]


def blocks(base, end):
    """Solver block sizes for a ladder the game never ends (pulls): `base` steps at first, coarser further up. (size, end)
    The end is out of reach of any income, not a limit; play() still goes step by step."""
    size = lambda e: base if e <= 20 * base else 5 * base if e <= 100 * base else 40 * base if e <= 800 * base else 400 * base
    return size, end


@dataclass
class Use:
    """Spending a stock for a yield, any number of times, with optional resetting stock caps."""
    name: str
    cost: dict
    scaled: dict = field(default_factory=dict)  # yield times the multiplier of the rank held at the time
    flat: dict = field(default_factory=dict)
    needs: list = field(default_factory=list)
    cap_daily: float = 0.0
    cap_weekly: float = 0.0
    cap_monthly: float = 0.0
    cap_season: float = 0.0
    cap_once: float = 0.0
    start_day: int = 1
    end_day: int = 10 ** 6
    group_cap: str = ""         # optional shared cap key across multiple uses
    group_period: str = ""      # "daily" | "weekly" | "monthly" | "season" | "once"
    group_limit: float = 0.0
    group_weight: float = 1.0   # how much of the shared cap one use takes
    season_id: int = 0          # for cap_season grouping
    until_region: int = 0       # if > 0, active only while lv["region"] < until_region
    until_rank: int = 0         # the same for the rank held
    power: float = 0.0          # Power it asks every time, not once: a fight that is fought again on every run
    outrank: int = 0            # from this rank on `power` is not asked (0 = always asked)
    pact: dict = field(default_factory=dict)    # bonus of the Astral Pact (tables.PACT): (scaled, flat) it adds a use at 100%

    def strong(self, rank, power):
        """Is `power()` enough for it at this rank?"""
        return not self.power or bool(self.outrank and rank >= self.outrank) or power() >= self.power

    def most(self):
        """(scaled, flat) of one use with every bonus the Pact can reach."""
        out = dict(self.scaled), dict(self.flat)
        for name, more in self.pact.items():
            for d, extra in zip(out, more):
                for i, v in extra.items():
                    d[i] = d.get(i, 0.0) + max(0.0, v) * PACT[name][-1]
        return out


def _wanted(x):
    """Whole times to do now of a wish of `x`: the nearest, and what it is off by stays in the wish for the days after."""
    return math.floor(x + 0.5)


def _whole(x):
    """The whole times in `x`; parts that add up to one within rounding count as one."""
    return math.floor(x + 1e-9 * max(1.0, x))


def _luck(name):
    """Where in its turn a chance offer starts, 0 to 1, from its name alone (FNV-1a): so they do not all come on one day."""
    h = 0xcbf29ce484222325
    for b in name.encode():
        h = (h ^ b) * 0x100000001b3 & 0xffffffffffffffff
    return h / 2.0 ** 64


def _offered(cap, luck, period):
    """How many are there in this period: a whole limit is always there, one of 0.3 a day comes whole on 3 days in 10."""
    return cap if cap == math.floor(cap) else math.floor(cap * (period + 1) + luck) - math.floor(cap * period + luck)


def _waiting(late, owed):
    """What still waits in the evening, in the order the next morning would put it: `play` does what comes first, first."""
    out = {k: v for k, v in late.items() if abs(v) > 1e-9}
    for k, v in owed.items():
        if abs(v) > 1e-9:
            out[k] = out.get(k, 0.0) + v
    return out


class Calc:
    def __init__(self, first_day, last_day):
        self.first, self.last = first_day, last_day
        self.ladders, self.uses = {}, {}
        self.have = defaultdict(float)          # held at the start
        self.base = defaultdict(float)          # item: a day, with no gate
        self.once = defaultdict(float)          # (day, item): amount
        self.materials = set()                  # items only a rank asks for
        self.hold = {}                          # item: most that can be held (overflow clipped), a number or one per rank
        self.counted = set()                    # items whose one open-ended use takes all there is, every day
        self.max_stock = {}                     # item: LP end-of-period reserve cap (excess is spent/thrown, never clipped)
        self.mult = [1.0]                       # the rank's multiplier on `scaled` yields
        self.limits = []                        # (what, table), for the printout
        self.outside = []                       # systems not inside yet
        self.targets = {}                       # server day: weight in the goal
        self.every_day = 0.0                    # weight in the goal of all days together: earlier is better
        self.strength = None                    # see strength.py
        self.awards = []                        # (day, f(levels, Power) -> {item: amount}): paid for what has been reached by then
        self.min_season_score = 0.0             # optional CLI constraint on season score
        self.season_score_items = []            # [(season_num, end_day, score_item)]
        self.tutors = {}                        # class number in its line: region level its tutor's area needs
        self.own = False                        # materials belong to the upgrades that are due for them, the earliest due first
        self.exact = False                      # a use the plan names is the one that is done, as long as it can be; only else the best version of it
        self.versions = {}                      # use: [the same run at the same price, worst first]
        self.class_start = "-@0"                # class levels held at the start @ prayers made by then
        self.config = {}                        # CLI flags (rank_bracket, bounties_per_day, etc.)
        self.group_caps = {}                    # group_cap -> (period, limit)
        self.pools = {}                         # ladder: the ladders that share what the plan gives any of them
        self.flow_factor = {}                   # item: f(levels) -> multiplier on everything that comes in a day of it
        self.u0 = dict(w={}, m={}, s={}, o={}, g={}); self.carry = {}; self.group_period_of = {}
        self.extra_marks = set()                # planner-chosen period split points (adaptive refinement)

    snap_at = frozenset()
    owed0 = {}
    power0 = 0.0                # Power on the evening before the first day
    checking = True
    stop_day = 10 ** 6
    # `play` remembers its last run (`before`) and goes on from the last day nothing had changed until then. Only for accounts that
    # nothing but the gates of areas and dungeon runs changes (`year.raise_gates`); `before` may also come from an account built the same way.
    remember = False
    before = None
    MARKS = 20                  # days between the evenings it can go on from

    def start_from(self, day, st):
        """Go on from the evening of `day` - 1."""
        self.first = day
        for n, v in st["lv"].items():
            self.ladders[n].start = v
        self.have = defaultdict(float, st["have"]); self.u0 = st["u0"]; self.carry = st["carry"]; self.owed0 = st["owed"]
        self.strength.prefix = st["h"]; self.power0 = st["power"]

    def limit(self, what, table):
        self.limits.append((what, table))

    def income(self, item, a_day, gate=None):
        """A daily income, from the start or from a ladder's level on."""
        if not a_day:
            return
        if gate is None:
            self.base[item] += a_day
            return
        lad = self.ladders[gate[0]]
        lv = min(max(gate[1], 1), len(lad.steps))
        f = lad.steps[lv - 1].flow
        f[item] = f.get(item, 0.0) + a_day

    # ------------------------------------------------------------ dates
    def earliest(self):
        """First day each level could be there by its date gates alone."""
        memo, open_ = {}, set()
        sys.setrecursionlimit(20000)

        def at(name, level):
            lad = self.ladders[name]
            if level <= lad.start:
                return self.first
            if level > len(lad.steps):
                return 10 ** 6
            if (name, level) not in memo:
                if (name, level) in open_:
                    raise ValueError(f"gates go round in a circle at {name} {level}")
                open_.add((name, level))
                s = lad.steps[level - 1]
                base_day = max(s.day, lad.season_start) if lad.season_start else s.day
                memo[name, level] = max(
                    [at(name, level - 1), base_day]
                    + [at(a, b) for a, b in s.needs if a in self.ladders]
                    + ([at(lad.within, level)] if lad.within and lad.within in self.ladders else [])
                )
            return memo[name, level]

        return {n: [at(n, i) for i in range(len(l.steps) + 1)] for n, l in self.ladders.items()}

    def grid(self):
        """Period boundaries of the solver: season starts and ends, then rank unlock and gate dates at least `STEP` days apart.
        The solver only starts the search, which works on single days (measured 2026-12-30, 113 days: every date 265 s and
        14.965 after the same search, 4 days apart 133 s and 14.998). An event that comes back every week needs only the days
        it ends on: its first day is the day after the one before, and a date of its own doubled the solver's work."""
        marks = {self.first, self.last, *[d for d in self.targets if self.first <= d <= self.last], *self.extra_marks}
        gated = set()
        seasons = {s_end for _snum, s_end, _sc in self.season_score_items}
        for l in self.ladders.values():
            if l.season_start:
                marks.add(l.season_start - 1)
                (marks if l.season_end in seasons else gated).add(l.season_start)
            if l.season_end:
                marks.add(l.season_end)
        for _snum, s_end, _sc in self.season_score_items:
            marks.add(s_end)
        if "rank" in self.ladders:
            for s in self.ladders["rank"].steps:
                if s.day < 10 ** 6:
                    gated.update((s.day - 1, s.day))
        gates = {q for u in self.uses.values() for q, _ in u.needs if q in self.ladders and len(self.ladders[q].steps) == 1}
        for s in (s for n in gates for s in self.ladders[n].steps):
            if s.day < 10 ** 6:
                gated.add(s.day)
        out = {d for d in marks if self.first <= d <= self.last}
        for d in sorted(d for d in gated if self.first <= d <= self.last):
            if min(abs(d - x) for x in out) >= STEP:
                out.add(d)
        return sorted(out)

    def weights(self):
        days = self.grid()
        lens = np.diff([self.first - 1] + days)
        return {d: self.targets.get(d, 0.0) + self.every_day * n / lens.sum() for d, n in zip(days, lens)}

    # ------------------------------------------------------------ solve
    def solve_earned(self, ref, rounds=8, say=None, near=None):
        """`solve` with every gate shut until it is really reached: in the path `ref` itself, or in full in the answer before.
        In one solve a gate can stand open in part, and what comes through it then helps to pay for the gate. Here an answer
        never pays for a gate with what is behind it. Each round only opens more, so the rounds end by themselves."""
        days = self.grid()
        reached = {n: [ref[d]["levels"].get(n, l.start) for d in days] for n, l in self.ladders.items()}
        power, gain, out = [ref[d]["power"] for d in days], {}, None
        for k in range(rounds):
            out = self.solve(ref, (reached, power), gain, near)
            if say:
                say(k, out)
            lv = {n: [max(a, b) for a, b in zip(v, out["levels"][n])] for n, v in reached.items()}
            pw = [max(a, out["power"][d]) for a, d in zip(power, days)]
            if out["opened"](lv, pw) == out["opened"](reached, power):
                break
            reached, power = lv, pw
        return out

    def solve(self, ref, earned=None, gain=None, near=None):
        """One LP solve. `ref`: {day: {"levels", "passive"}} around which Power gains are linearized.
        `earned`: (levels per ladder, Power) per period that count as reached; without it gates open in part (`solve_earned`).
        `gain`: a dict that keeps the gains of `ref` from one solve to the next.
        `near`: how many periods earlier or later than in `ref` a level may come (None: any). The gains hold only near
        `ref`; a level it never takes may come within as much progress as `ref` makes in that time, at least two blocks."""
        days = self.grid()
        T = len(days)
        lens = np.diff([self.first - 1] + days)
        early = self.earliest()
        # what an award pays is known from the path the solve is made around; `play` works it out again from its own
        dated = dict(self.once)
        for day, pays in self.awards:
            if day in ref:
                for i, v in pays(ref[day]["levels"], ref[day].get("power", 0.0)).items():
                    self.once[day, i] += v
        n = 0
        upper, lower = [], []

        def var(hi=np.inf):
            nonlocal n
            upper.append(hi)
            lower.append(0.0)
            n += 1
            return n - 1

        rows, cols, vals, lo, hi = [], [], [], [], []

        def row(terms, a, b):
            idx = len(hi)
            for c, v in terms:
                if c >= 0 and v:
                    rows.append(idx)
                    cols.append(c)
                    vals.append(float(v))
            lo.append(a)
            hi.append(b)
            return idx

        ends = {n_: l.ends() for n_, l in self.ladders.items()}
        span = {name: list(zip([l.start] + ends[name][:-1], ends[name])) for name, l in self.ladders.items()}

        def block_of(name, level):
            return next(k for k, (a, b) in enumerate(span[name]) if level <= b)

        # ---- Precompute items, block totals, and rigorous table-driven supply upper bound sup[i, t]
        items = sorted(
            {i for l in self.ladders.values() for s in l.steps for d in (s.cost, s.gives, s.flow) for i in d}
            | {i for u in self.uses.values() for d in (u.cost, *u.most()) for i in d}
            | set(self.base.keys())
            | {i for (_, i) in self.once.keys()}
            | set(self.have.keys()),
            key=str,
        )
        tot = {}
        for name, l in self.ladders.items():
            for k, (a, b) in enumerate(span[name]):
                c = [defaultdict(float) for _ in range(2)]
                for s in l.steps[a:b]:
                    for i, v in s.gives.items():
                        c[0][i] += v
                    for i, v in s.cost.items():
                        c[0][i] -= v
                    for i, v in s.flow.items():
                        c[1][i] += v
                tot[name, k] = c

        blocks_by_item = defaultdict(list)
        pos_flow_sum = defaultdict(float)
        for name in self.ladders:
            for k in range(len(span[name])):
                g_map, f_map = tot[name, k]
                for i in {**g_map, **f_map}:
                    gv, fv = g_map.get(i, 0.0), f_map.get(i, 0.0)
                    blocks_by_item[i].append((name, k, gv, fv))
                    if fv > 0.0:
                        pos_flow_sum[i] += fv
        held_pos_flow = defaultdict(float)
        held_ladders_by_item = defaultdict(list)
        for name, l in self.ladders.items():
            if l.start > 0:
                per_i = defaultdict(float)
                for s in l.steps[:l.start]:
                    for i, fv in s.flow.items():
                        if fv > 0.0:
                            held_pos_flow[i] += fv
                        per_i[i] += fv
                for i, tot_hf in per_i.items():
                    if tot_hf:
                        held_ladders_by_item[i].append((name, tot_hf))

        rank = self.ladders["rank"]
        highest = [max([rank.start] + [r for r in range(len(rank.steps) + 1) if early["rank"][r] <= d]) for d in days]
        classes = [list(range(max(rank.start, h - 3), h + 1)) for h in highest]
        ranks = [i for i in range(rank.start, len(rank.steps) + 1)]

        # Safe upper-bound multipliers for flow_factor and ladder.factor (evaluated at max reachable levels)
        max_lv_by_t = [
            {nm: max([ld.start] + [lv_i for lv_i in range(len(ld.steps) + 1) if early[nm][lv_i] <= d]) for nm, ld in self.ladders.items()}
            for d in days
        ]
        max_ff = {}
        for i in items:
            if i in self.flow_factor:
                vals_f = []
                for t in range(T):
                    try:
                        vals_f.append(max(1.0, float(self.flow_factor[i](max_lv_by_t[t]))))
                    except Exception:
                        vals_f.append(10.0)
                max_ff[i] = vals_f
            else:
                max_ff[i] = [1.0] * T
        max_lf = {}
        for nm, ld in self.ladders.items():
            if ld.factor:
                vals_l = []
                for t in range(T):
                    try:
                        vals_l.append(max(1.0, float(ld.factor(max_lv_by_t[t]))))
                    except Exception:
                        vals_l.append(10.0)
                max_lf[nm] = vals_l
            else:
                max_lf[nm] = [1.0] * T

        # Propagate table-driven cumulative supply upper bound sup[i, t] up to days[t]
        once_by_t = defaultdict(float)
        for (q, i), v in self.once.items():
            if v > 0 and self.first <= q <= self.last:
                once_by_t[i, q] += v
        once_cum = defaultdict(float)
        for i in items:
            acc_o = 0.0
            ti_o = 0
            for q in range(self.first, self.last + 1):
                acc_o += once_by_t.get((i, q), 0.0)
                while ti_o < T and days[ti_o] == q:
                    once_cum[i, ti_o] = acc_o
                    ti_o += 1
        # Precompute positive gives & flow per ladder block date-reachability
        def _use_max_runs(u, d_end, cur_sup):
            if u.start_day > d_end or not u.cost:
                return 0.0
            for q, lv in u.needs:
                if q in self.ladders and lv <= len(self.ladders[q].steps) and early[q][lv] > d_end:
                    return 0.0
            k_m = np.inf
            for ci, cv in u.cost.items():
                if cv > 0:
                    av = cur_sup.get(ci, 0.0)
                    if av <= 0.0:
                        return 0.0
                    k_m = min(k_m, av / cv)
            if not np.isfinite(k_m):
                return 0.0
            d_s = max(self.first, u.start_day)
            d_e = min(d_end, u.end_day)
            act_d = max(d_e - d_s + 1, 0)
            if act_d <= 0:
                return 0.0
            if u.cap_once > 0:
                k_m = min(k_m, u.cap_once)
            if u.cap_season > 0:
                k_m = min(k_m, u.cap_season)
            if u.cap_daily > 0:
                k_m = min(k_m, u.cap_daily * act_d)
            if u.cap_weekly > 0:
                n_wk = (d_e - 1) // 7 - (d_s - 1) // 7 + 1
                k_m = min(k_m, u.cap_weekly * n_wk)
            if u.cap_monthly > 0:
                n_mo = (d_e - 1) // 30 - (d_s - 1) // 30 + 1
                k_m = min(k_m, u.cap_monthly * n_mo)
            return max(k_m, 0.0)

        # Classify uses so buy-for-Dawnium cannot artificially inflate TP_GROSS -> DAWN in a cycle
        # DAWN id is 2 in tables.py
        DAWN_ID = 2
        top = {n: u.most() for n, u in self.uses.items()}      # what a use can pay with every bonus the Pact can reach
        non_dawn_uses = []
        dawn_buy_uses = []
        rebate_uses = []
        for uname, u in self.uses.items():
            if uname.startswith("count ") or uname in ("standard prayer", "covenite premium prayer"):
                rebate_uses.append((uname, u))
            elif DAWN_ID in u.cost:
                dawn_buy_uses.append((uname, u))
            else:
                non_dawn_uses.append((uname, u))

        # Precompute each item's positive ladder gives/flows sorted by earliest day
        lad_gives_t = [defaultdict(float) for _ in range(T)]
        lad_flows_t = [defaultdict(float) for _ in range(T)]
        for name, l in self.ladders.items():
            for s_idx, s in enumerate(l.steps):
                d_open = early[name][s_idx + 1]
                if d_open > self.last:
                    break
                for t in range(T):
                    if d_open <= days[t]:
                        if s_idx >= l.start:
                            for gi, gv in s.gives.items():
                                if gv > 0:
                                    lad_gives_t[t][gi] += gv
                        for fi, fv in s.flow.items():
                            if fv > 0:
                                lad_flows_t[t][fi] += fv * max_lf[name][t]

        sup = {}
        for t, d in enumerate(days):
            elapsed_t = float(d - self.first + 1)
            mult_max_t = self.mult[highest[t]] if highest[t] < len(self.mult) else self.mult[-1]
            # Stage A: direct sources (have, base, once, date-reachable ladder gives & flows)
            base_s = {}
            for i in items:
                val = max(self.have.get(i, 0.0), 0.0)
                val += self.base.get(i, 0.0) * max_ff[i][t] * elapsed_t
                val += once_cum.get((i, t), 0.0)
                val += lad_gives_t[t].get(i, 0.0)
                val += lad_flows_t[t].get(i, 0.0) * max_ff[i][t] * elapsed_t
                if val > 0.0:
                    base_s[i] = val
            # Stage B: non-DAWN-buying uses (3 passes handles stamina/tools/fruit/bingo/wheel/sell->TP_GROSS->DAWN)
            cur_s = dict(base_s)
            for _ in range(3):
                nxt = dict(base_s)
                for _un, u in non_dawn_uses:
                    km = _use_max_runs(u, d, cur_s)
                    if km <= 0.0:
                        continue
                    for oi, ov in top[_un][1].items():
                        if ov > 0:
                            nxt[oi] = nxt.get(oi, 0.0) + km * ov
                    if u.scaled:
                        for oi, ov in top[_un][0].items():
                            if ov > 0:
                                nxt[oi] = nxt.get(oi, 0.0) + km * ov * mult_max_t
                cur_s = nxt
            # Stage C: DAWN-buying uses (1 pass from cur_s[DAWN], without feeding back into TP_GROSS)
            dawn_avail = dict(cur_s)
            for _un, u in dawn_buy_uses:
                km = _use_max_runs(u, d, dawn_avail)
                if km <= 0.0:
                    continue
                for oi, ov in top[_un][1].items():
                    if ov > 0 and oi != "TP_GROSS":
                        cur_s[oi] = cur_s.get(oi, 0.0) + km * ov
                if u.scaled:
                    for oi, ov in top[_un][0].items():
                        if ov > 0 and oi != "TP_GROSS":
                            cur_s[oi] = cur_s.get(oi, 0.0) + km * ov * mult_max_t
            # Stage D: repeating rebates & prayer conversions (6 passes so geometric tails converge)
            stage_c = dict(cur_s)
            for _ in range(6):
                nxt = dict(stage_c)
                for _un, u in rebate_uses:
                    km = _use_max_runs(u, d, cur_s)
                    if km <= 0.0:
                        continue
                    for oi, ov in top[_un][1].items():
                        if ov > 0:
                            nxt[oi] = nxt.get(oi, 0.0) + km * ov
                # Also convert any newly rebated badge/pet mats via non-DAWN uses if helpful (cap safely)
                cur_s = nxt
            # Re-run one pass of non-DAWN shop/cooking/fatum uses from Stage D for items that got rebate inflow (e.g. tools from spent:115, Stellatie from trips)
            for _un, u in non_dawn_uses:
                if "TP_GROSS" in u.flat or "TP_GROSS" in u.cost:
                    continue
                km_new = _use_max_runs(u, d, cur_s)
                km_old = _use_max_runs(u, d, stage_c)
                dk = km_new - km_old
                if dk > 0.0:
                    for oi, ov in top[_un][1].items():
                        if ov > 0:
                            cur_s[oi] = cur_s.get(oi, 0.0) + dk * ov
                    if u.scaled:
                        for oi, ov in top[_un][0].items():
                            if ov > 0:
                                cur_s[oi] = cur_s.get(oi, 0.0) + dk * ov * mult_max_t
            for i in items:
                sup[i, t] = cur_s.get(i, 0.0)

        # Ladders referenced by gates must never be supply-pruned
        gate_targets = (
            {q for l in self.ladders.values() for s in l.steps for q, _ in s.needs}
            | {q for u in self.uses.values() for q, _ in u.needs}
            | {l.within for l in self.ladders.values() if l.within}
            | {"region", "rank", "level"}
        )

        # x[name][k][t]: share of block k done by end of period t; -1 if ruled out by dates or table supply bound
        x = {}
        for name, l in self.ladders.items():
            is_sink = (
                name not in gate_targets
                and not l.free
                and (
                    name in {"dish", "prayer", "pet_gacha", "pet_copy", "voucher", "astral"}
                    or name.startswith("badge_")
                    or name.endswith(" refine")
                )
            )
            cum_cost = defaultdict(float)
            mat = []
            for k, e in enumerate(ends[name]):
                blk_costs = {ci: -gv for ci, gv in tot[name, k][0].items() if gv < 0.0}
                row_x = []
                for t, d in enumerate(days):
                    ok = early[name][e] <= d and (not l.season_end or d <= l.season_end)
                    if ok and is_sink and blk_costs:
                        if any(sup.get((ci, t), 0.0) <= 1e-9 for ci in blk_costs):
                            ok = False
                        elif len(blk_costs) == 1:
                            ci = next(iter(blk_costs))
                            if cum_cost[ci] > sup.get((ci, t), 0.0) * (1 + 1e-9):
                                ok = False
                    row_x.append(var(1.0) if ok else -1)
                for ci, cv in blk_costs.items():
                    cum_cost[ci] += cv
                mat.append(row_x)
            x[name] = np.array(mat, dtype=int).reshape(len(ends[name]), T)

        def held(r, t):
            up = lambda q: -2 if q <= rank.start else -1 if q > len(rank.steps) or t == 0 else int(x["rank"][q - rank.start - 1][t - 1])
            a, b = up(r), up(r + 1)
            if r == classes[t][0]:
                a = -2
            if t == 0:
                a = -2 if r == rank.start else -1
                b = -1
            return (1.0 if a == -2 else 0.0), ([(a, 1.0)] if a >= 0 else []) + ([(b, -1.0)] if b >= 0 else []), a != -1

        for name, l in self.ladders.items():
            prev_need_bk = {}
            for k, (a, b) in enumerate(span[name]):
                need = {}
                for s in l.steps[a:b]:
                    for q, lv in s.needs:
                        if q in self.ladders and lv > self.ladders[q].start:
                            need[q] = max(need.get(q, 0), lv)
                cur_need_bk = {q: block_of(q, lv) for q, lv in need.items()}
                for t in range(T):
                    v = x[name][k][t]
                    if v < 0:
                        continue
                    if t and x[name][k][t - 1] >= 0:
                        row([(x[name][k][t - 1], 1), (v, -1)], -np.inf, 0)
                    if k:
                        row([(v, 1), (x[name][k - 1][t], -1)], -np.inf, 0)
                    for q, bk in cur_need_bk.items():
                        # Transitive reduction: block k-1 already enforces gate >= bk in period t
                        if k and prev_need_bk.get(q, -1) >= bk and x[name][k - 1][t] >= 0:
                            continue
                        qv = x[q][bk][t]
                        if qv >= 0:
                            row([(v, 1), (qv, -1)], -np.inf, 0)
                        else:
                            upper[v] = 0.0
                    if l.within and l.within in self.ladders:
                        wv = x[l.within][min(k, len(span[l.within]) - 1)][t]
                        if wv >= 0:
                            row([(v, 1), (wv, -1)], -np.inf, 0)
                prev_need_bk = {q: max(prev_need_bk.get(q, -1), bk) for q, bk in cur_need_bk.items()}

        # ---- gates that count as reached (`solve_earned`): a Power gate from the period that Power is there, a use once
        # every level it needs is there in full
        asked = {(name, k): p for name, l in self.ladders.items() for k, (a, b) in enumerate(span[name])
                 if (p := max((s.power for s in l.steps[a:b]), default=0.0)) > 0}
        needed = sorted({(q, lv) for u in self.uses.values() for q, lv in u.needs if q in self.ladders and lv > self.ladders[q].start})

        def opened(lvs, pws):
            """Which gates are open in which period; what decides whether another round can change anything. Power is asked
            once: a gate stays open when a new season takes Power away again."""
            now = frozenset((n, t) for n, u in self.uses.items() if u.power for t in range(T) if u.strong(lvs["rank"][t], lambda: pws[t]))
            pws = np.maximum.accumulate(pws)
            return (frozenset((g, t) for g, p in asked.items() for t in range(T) if pws[t] >= p * (1 - 1e-6) or lvs[g[0]][t] >= span[g[0]][g[1]][1]),
                    frozenset((g, t) for g in needed for t in range(T) if lvs[g[0]][t] >= g[1] - 1e-3), now)

        is_open = opened(*earned) if earned else None
        if is_open:
            for (name, k) in asked:
                for t in range(T):
                    if x[name][k][t] >= 0 and ((name, k), t) not in is_open[0]:
                        # the areas of a block that ask less can still be done
                        a, b = span[name][k]
                        n_ok = max(earned[0][name][t] - a, 0)
                        for j, s_ in enumerate(self.ladders[name].steps[a:b], 1):
                            if s_.power > max(earned[1][:t + 1]):
                                break
                            n_ok = max(n_ok, j)
                        upper[x[name][k][t]] = min(upper[x[name][k][t]], n_ok / (b - a))

        kept = set()        # what the levels of `ref` that must stay cost: periods are coarser than days, see `loan`
        if near:
            for name, l in self.ladders.items():
                at = [ref[d]["levels"].get(name, l.start) for d in days]
                for t, d in enumerate(days):
                    if l.season_end and d > l.season_end:
                        continue
                    low, now = at[max(t - near, 0)] if t >= near else l.start, at[t]
                    if l.season_start and days[max(t - near, 0)] < l.season_start:
                        low = l.start
                    top = max(at[min(t + near, T - 1)], 2 * now - low)
                    more = 0
                    for k, (a, b) in enumerate(span[name]):
                        v = x[name][k][t]
                        if v < 0:
                            continue
                        if b <= low:
                            lower[v] = upper[v]
                            kept.update(i for i, g in tot[name, k][0].items() if g < 0)
                        elif a >= top:
                            more += 1
                            if more > 2:
                                upper[v] = 0.0

        # ---- stocks & uses (include period inflows in size[i, t] so flow currencies are properly scaled)
        size, most = {}, {}
        for i in items:
            big, came = 1.0, max(self.have.get(i, 0.0), 0.0)
            held_flow = held_pos_flow.get(i, 0.0)
            item_blocks = blocks_by_item.get(i, ())
            pfs = pos_flow_sum.get(i, 0.0)
            for t, d in enumerate(days):
                period_in = (self.base.get(i, 0.0) + held_flow) * lens[t] + sum(
                    self.once.get((q, i), 0.0) for q in range(d - int(lens[t]) + 1, d + 1)
                )
                came += period_in
                if period_in > big:
                    big = period_in
                for name, k, g, f in item_blocks:
                    if x[name][k][t] < 0:
                        continue
                    if t == 0 or x[name][k][t - 1] < 0:
                        if g > 0.0:
                            came += g
                        if abs(g) > big:
                            big = abs(g)
                    if f > 0.0:
                        fl = f * lens[t]
                        came += fl
                        if fl > big:
                            big = fl
                cap = self.hold.get(i)
                if isinstance(cap, (int, float)):
                    most[i, t] = cap + (self.base.get(i, 0.0) + held_flow + pfs) * lens[t]
                else:
                    most[i, t] = max(came, 1.0)
                size[i, t] = max(big, 1.0)

        # Unconditionally guaranteed minimum player level by period t from passive base XP alone
        guaranteed_lv = []
        if "level" in self.ladders:
            lv_lad = self.ladders["level"]
            rk_cap = len(lv_lad.steps)
            try:
                from .tables import RANKS as _RANKS
                if rank.start < len(_RANKS):
                    rk_cap = min(rk_cap, int(_RANKS[rank.start]["level_limit"]))
            except Exception:
                pass
            for d in days:
                g_xp = max(self.have.get("XP", 0.0), 0.0) + self.base.get("XP", 0.0) * max(d - self.first, 0)
                glv = lv_lad.start
                while glv < rk_cap:
                    need_xp = lv_lad.steps[glv].cost.get("XP", 0.0)
                    if need_xp <= g_xp:
                        g_xp -= need_xp
                        glv += 1
                    else:
                        break
                guaranteed_lv.append(glv)
        else:
            guaranteed_lv = [0] * T

        stock = {(i, t): var() for i in items for t in range(T)}
        use = {}
        use_cap = {}
        for uname, u in self.uses.items():
            for t, d in enumerate(days):
                p_start = d - int(lens[t]) + 1
                if d < u.start_day or p_start > u.end_day:
                    continue
                active_days = min(d, u.end_day) - max(p_start, u.start_day) + 1
                if active_days <= 0:
                    continue
                # Prune unreachable uses (gate impossible, until_* already passed at start, or zero supply of a cost item)
                impossible = bool(is_open and u.power and (uname, t) not in is_open[2])
                for q, lv in u.needs:
                    if q in self.ladders and lv > self.ladders[q].start:
                        bk = block_of(q, lv)
                        vg = x[q][bk][t - 1] if t else -1
                        if vg < 0 or upper[vg] == 0.0 or (is_open and ((q, lv), t - 1) not in is_open[1]):
                            impossible = True
                            break
                if impossible:
                    continue
                for ends_nm, at in (("region", u.until_region), ("rank", u.until_rank)):
                    if 0 < at <= self.ladders[ends_nm].start if ends_nm in self.ladders else False:
                        impossible = True
                        break
                if impossible:
                    continue
                if any(sup.get((ci, t), 1.0) <= 1e-9 for ci, cv in u.cost.items() if cv > 0):
                    continue
                d_cap = u.cap_daily * active_days if u.cap_daily > 0 else np.inf
                if u.cap_once > 0:
                    d_cap = min(d_cap, u.cap_once)
                if u.cap_season > 0:
                    d_cap = min(d_cap, u.cap_season)
                p_len = max(int(lens[t]), 1)
                if u.cap_weekly > 0:
                    n_wks = (d - 1) // 7 - (p_start - 1) // 7 + 1
                    d_cap = min(d_cap, u.cap_weekly * n_wks * p_len)
                if u.cap_monthly > 0:
                    n_mos = (d - 1) // 30 - (p_start - 1) // 30 + 1
                    d_cap = min(d_cap, u.cap_monthly * n_mos * p_len)
                if u.group_cap:
                    g_per = u.group_period or self.group_caps.get(u.group_cap, ("monthly", 0.0))[0]
                    g_lim = u.group_limit if u.group_limit > 0 else self.group_caps.get(u.group_cap, ("monthly", 0.0))[1]
                    if g_lim > 0 and u.group_weight > 0 and g_per in ("once", "season", "daily"):
                        d_cap = min(d_cap, g_lim / u.group_weight)
                use_cap[uname, t] = d_cap
                for r in (classes[t] if u.scaled else [None]):
                    if r is None or held(r, t)[2]:
                        use[uname, r, t] = var(hi=d_cap)

        pays = lambda r, t: self.mult[rank.start if r == classes[t][0] else r]
        by_item = defaultdict(list)
        for uname, u in self.uses.items():
            for i in (u.cost if u.scaled else ()):
                by_item[i].append(uname)

        for t in range(T):
            for i, names in by_item.items():
                for r in classes[t]:
                    active_u = [q for q in names if (q, r, t) in use]
                    if not active_u:
                        continue
                    c, terms, _ = held(r, t)
                    top = max(most[i, t], 1.0)
                    row([(use[q, r, t], self.uses[q].cost[i] / top) for q in active_u] + [(v, -w) for v, w in terms], -np.inf, c)
            for uname, u in self.uses.items():
                if u.cap_daily > 0 and u.scaled:
                    u_vars = [use[uname, r, t] for r in classes[t] if (uname, r, t) in use]
                    if u_vars:
                        d = days[t]
                        p_start = d - int(lens[t]) + 1
                        active_days = max(min(d, u.end_day) - max(p_start, u.start_day) + 1, 0)
                        row([(v, 1.0) for v in u_vars], -np.inf, u.cap_daily * active_days)
                u_cap_t = use_cap.get((uname, t), np.inf)
                for q, lv in u.needs:
                    if q not in self.ladders or lv <= self.ladders[q].start:
                        continue
                    u_vars = [use[uname, r, t] for r in ([None] + classes[t]) if (uname, r, t) in use]
                    if not u_vars:
                        continue
                    bk = block_of(q, lv)
                    if q == "level" and t > 0 and span["level"][bk][1] <= guaranteed_lv[t - 1]:
                        continue
                    per = next(iter(u.cost.values()), 1.0)
                    i = next(iter(u.cost.keys()), None)
                    sup_max = (sup.get((i, t), most.get((i, t), 1.0)) / max(per, 1e-9)) if i is not None else np.inf
                    if np.isfinite(u_cap_t):
                        u_max = max(min(u_cap_t, sup_max), 1.0)
                    elif i is not None:
                        top = max(sup.get((i, t), most.get((i, t), 1.0)), 1e4 if self.hold.get(i) == 0.0 else 1.0)
                        u_max = max(top / max(per, 1e-9), 1.0)
                    else:
                        u_max = 1.0
                    v = x[q][bk][t - 1] if t else -1
                    row([(uv, 1.0 / u_max) for uv in u_vars] + [(v, -1.0)], -np.inf, 0.0)
                for ends, at in (("region", u.until_region), ("rank", u.until_rank)):
                    if at <= 0 or ends not in self.ladders or at > len(self.ladders[ends].steps):
                        continue
                    if at <= self.ladders[ends].start:
                        rv_shut = [use[uname, r, t] for r in ([None] + classes[t]) if (uname, r, t) in use]
                        if rv_shut:
                            row([(uv, 1.0) for uv in rv_shut], -np.inf, 0.0)
                        continue
                    u_vars = [use[uname, r, t] for r in ([None] + classes[t]) if (uname, r, t) in use]
                    if u_vars:
                        per = next(iter(u.cost.values()), 1.0)
                        i = next(iter(u.cost.keys()), None)
                        sup_max = (sup.get((i, t), most.get((i, t), 1.0)) / max(per, 1e-9)) if i is not None else np.inf
                        if np.isfinite(u_cap_t):
                            u_max = max(min(u_cap_t, sup_max), 1.0)
                        else:
                            top = max(most.get((i, t), 1.0), 1.0)
                            u_max = max(min(top / max(per, 1e-9), sup_max), 1.0)
                        bk = block_of(ends, at)
                        rv = x[ends][bk][t - 1] if t else -1
                        if rv >= 0:
                            # active only while the level is below `at`: u/u_max + rv <= 1
                            row([(uv, 1.0 / u_max) for uv in u_vars] + [(rv, 1.0)], -np.inf, 1.0)

        # ---- Resetting stock caps (weekly, monthly, season, once) & shared group caps
        # Use proportional calendar-bucket overlap so coarse multi-week periods (lens[t] = 28)
        # get all weeks/months they span rather than collapsing to 1x cap_weekly / cap_monthly.
        group_buckets = defaultdict(list)
        for uname, u in self.uses.items():
            if u.cap_weekly > 0:
                by_w = defaultdict(list)
                for t, d in enumerate(days):
                    p_start = d - int(lens[t]) + 1
                    p_len = max(int(lens[t]), 1)
                    wk_lo, wk_hi = (p_start - 1) // 7, (d - 1) // 7
                    for wk in range(wk_lo, wk_hi + 1):
                        ov = min(d, (wk + 1) * 7) - max(p_start, wk * 7 + 1) + 1
                        if ov <= 0:
                            continue
                        share = ov / p_len
                        for r in ([None] + classes[t]):
                            if (uname, r, t) in use:
                                by_w[wk].append((use[uname, r, t], share))
                for wk, vs in by_w.items():
                    row(vs, -np.inf, max(u.cap_weekly - self.u0['w'].get((uname, wk), 0.0), 0.0))
            if u.cap_monthly > 0:
                by_m = defaultdict(list)
                for t, d in enumerate(days):
                    p_start = d - int(lens[t]) + 1
                    p_len = max(int(lens[t]), 1)
                    mo_lo, mo_hi = (p_start - 1) // 30, (d - 1) // 30
                    for mo in range(mo_lo, mo_hi + 1):
                        ov = min(d, (mo + 1) * 30) - max(p_start, mo * 30 + 1) + 1
                        if ov <= 0:
                            continue
                        share = ov / p_len
                        for r in ([None] + classes[t]):
                            if (uname, r, t) in use:
                                by_m[mo].append((use[uname, r, t], share))
                for mo, vs in by_m.items():
                    row(vs, -np.inf, max(u.cap_monthly - self.u0['m'].get((uname, mo), 0.0), 0.0))
            if u.cap_season > 0:
                vs = [use[uname, r, t] for t in range(T) for r in ([None] + classes[t]) if (uname, r, t) in use]
                if vs:
                    row([(v, 1.0) for v in vs], -np.inf, max(u.cap_season - self.u0['s'].get((uname, u.season_id), 0.0), 0.0))
            if u.cap_once > 0:
                vs = [use[uname, r, t] for t in range(T) for r in ([None] + classes[t]) if (uname, r, t) in use]
                if vs:
                    row([(v, 1.0) for v in vs], -np.inf, max(u.cap_once - self.u0['o'].get(uname, 0.0), 0.0))
            if u.group_cap:
                period = u.group_period or self.group_caps.get(u.group_cap, ("monthly", 0.0))[0]
                self.group_period_of[u.group_cap] = period
                limit = u.group_limit if u.group_limit > 0 else self.group_caps.get(u.group_cap, ("monthly", 0.0))[1]
                if limit > 0:
                    for t, d in enumerate(days):
                        p_start = d - int(lens[t]) + 1
                        p_len = max(int(lens[t]), 1)
                        if period == "weekly":
                            span_buckets = [
                                (wk, (min(d, (wk + 1) * 7) - max(p_start, wk * 7 + 1) + 1) / p_len)
                                for wk in range((p_start - 1) // 7, (d - 1) // 7 + 1)
                            ]
                        elif period == "monthly":
                            span_buckets = [
                                (mo, (min(d, (mo + 1) * 30) - max(p_start, mo * 30 + 1) + 1) / p_len)
                                for mo in range((p_start - 1) // 30, (d - 1) // 30 + 1)
                            ]
                        elif period == "daily":
                            span_buckets = [(t, 1.0)]
                        elif period == "season":
                            span_buckets = [(u.season_id, 1.0)]
                        else:
                            span_buckets = [(0, 1.0)]
                        for key, share in span_buckets:
                            if share <= 0:
                                continue
                            for r in ([None] + classes[t]):
                                if (uname, r, t) in use:
                                    group_buckets[(u.group_cap, key, limit)].append((use[uname, r, t], share * u.group_weight / limit))
        for (gc, gk, _limit), vs in group_buckets.items():
            per = self.group_period_of.get(gc)
            row(vs, -np.inf, 1.0 if per == "daily" else max(1.0 - self.u0["g"].get((gc, gk), 0.0) / _limit, 0.0))

        # ---- Item balance constraints (record row index for exact dual shadow prices)
        uses_by_item = defaultdict(list)
        for uname, u in self.uses.items():
            for i in {**u.cost, **u.most()[1], **u.most()[0]}:
                uses_by_item[i].append((uname, u))

        lad_factor = {
            (name, t): (l.factor(ref[days[t - 1] if t else self.first]["levels"]) if l.factor else 1.0)
            for name, l in self.ladders.items()
            for t in range(T)
        }
        balance_rows = {}
        loan = {(i, t): var() for i in kept for t in range(T)}     # dear: only where keeping `ref` does not add up in periods
        for i in items:
            u_list = uses_by_item.get(i, ())
            item_blocks = blocks_by_item.get(i, ())
            item_held = held_ladders_by_item.get(i, ())
            for t, d in enumerate(days):
                z = size[i, t]
                now = [(stock[i, t], -1.0)]
                more = self.flow_factor[i](ref[days[t - 1] if t else self.first]["levels"]) if i in self.flow_factor else 1.0
                rhs = self.base.get(i, 0.0) * more * lens[t] + sum(
                    self.once.get((q, i), 0.0) for q in range(d - int(lens[t]) + 1, d + 1)
                )
                if t:
                    now.append((stock[i, t - 1], size[i, t - 1] / z))
                else:
                    rhs += self.have.get(i, 0.0)
                for name, tot_hf in item_held:
                    rhs += tot_hf * lad_factor[name, t] * more * lens[t]
                for name, k, g, w in item_blocks:
                    v = x[name][k][t]
                    b = x[name][k][t - 1] if t else -1
                    if g and v >= 0:
                        now += [(v, g / z), (b, -g / z)]
                    if w and b >= 0:
                        now.append((b, w * lad_factor[name, t] * more * lens[t] / z))
                for uname, u in u_list:
                    for r in ([None] + classes[t]):
                        q = use.get((uname, r, t))
                        if q is None:
                            continue
                        y = (u.scaled.get(i, 0.0) * pays(r, t) if u.scaled else 0.0) + u.flat.get(i, 0.0) - u.cost.get(i, 0.0)
                        for name, (sc, fl) in u.pact.items():
                            y += PACT[name][int(ref[days[t - 1] if t else self.first]["levels"].get("astral", 0))] * (sc.get(i, 0.0) * (pays(r, t) if sc else 0.0) + fl.get(i, 0.0))
                        if y:
                            now.append((q, y / z))
                if (i, t) in loan:
                    now.append((loan[i, t], 1.0))
                ridx = row(now, -rhs / z, np.inf)
                balance_rows[(i, t)] = ridx
                cap = self.hold.get(i)
                if isinstance(cap, (int, float)):
                    upper[stock[i, t]] = cap / z
                elif i in self.max_stock:
                    upper[stock[i, t]] = float(self.max_stock[i]) / z
                elif cap:
                    now_c, c0 = [(stock[i, t], z)], 0.0
                    for r in ranks:
                        if r > rank.start:
                            rv = int(x["rank"][r - rank.start - 1][t])
                            if rv >= 0:
                                now_c += [(rv, -(cap[r] - cap[r - 1]))]
                        else:
                            c0 = cap[r]
                    keep = max([cap[r] for r in ranks if early["rank"][r] <= d])
                    row([(c, v / keep) for c, v in now_c], -np.inf, c0 / keep)

        # ---- Optional minimum Season Score constraint
        if self.min_season_score > 0:
            for _snum, s_end, sc_item in self.season_score_items:
                if self.first <= s_end <= self.last and sc_item in items:
                    t_end = next((ti for ti, d in enumerate(days) if d >= s_end), None)
                    if t_end is not None:
                        z = size[sc_item, t_end]
                        row([(stock[sc_item, t_end], z)], self.min_season_score, np.inf)

        # ---- Power around the reference path, its gates (via one Power[t] var per period), and the goal
        gain = {} if gain is None else gain
        if not gain:
            gain.update(enumerate(self.strength.gains(self, ref, days, span, early=early, active_blocks=x)))
        value = np.zeros(n)
        weight = np.array(list(self.weights().values()))
        price, stretch = 5.0, {}
        # Keep stretch slots fixed across rounds even when "region" gains Step.power after Round 1
        gate_ladders = [name for name, l in self.ladders.items() if name == "region" or any(s.power for s in l.steps)]
        gates_by_name = {
            name: [
                (k, max(s.power for s in self.ladders[name].steps[a:b]))
                for k, (a, b) in enumerate(span[name])
                if any(s.power for s in self.ladders[name].steps[a:b])
            ]
            for name in gate_ladders
        }
        for t in range(T):
            p0, terms = gain[t]
            const = p0 - sum(g * at for _, _, g, at in terms)
            live = [(int(x[name][k][t]), g) for name, k, g, _ in terms if x[name][k][t] >= 0]
            for v, g in live:
                value[v] += g * weight[t] / p0
            p_var = var()
            row([(p_var, -1.0)] + [(v, g / p0) for v, g in live], -const / p0, np.inf)
            if is_open:
                for (name, k), p in asked.items():
                    if x[name][k][t] >= 0 and ((name, k), t) in is_open[0] and not (t and ((name, k), t - 1) in is_open[0]) \
                            and ref[days[t]]["levels"].get(name, 0) < span[name][k][1]:
                        stretch[t, name, k] = var()
                        row([(stretch[t, name, k], 1.0), (p_var, 1.0), (int(x[name][k][t]), -p / p0)], 0.0, np.inf)
                continue
            for name in gate_ladders:
                was, need = 0.0, []
                for k, p in gates_by_name.get(name, ()):
                    if x[name][k][t] >= 0 and p > was:
                        need.append((int(x[name][k][t]), p - was))
                        was = p
                st_v = var()
                stretch[t, name] = st_v
                if need:
                    row([(st_v, 1.0), (p_var, 1.0)] + [(v, -g / p0) for v, g in need], 0.0, np.inf)
                else:
                    upper[st_v] = 0.0
                    row([(st_v, 1.0)], 0.0, np.inf)

        value = np.concatenate([value, np.zeros(n - len(value))])
        for v in [*stretch.values(), *loan.values()]:
            value[v] = -price

        A = csr_matrix((vals, (rows, cols)), shape=(len(hi), n))
        A.data[abs(A.data) < 1e-8] = 0.0
        A.eliminate_zeros()
        lo_arr, hi_arr = np.array(lo), np.array(hi)
        lower_arr, upper_arr = np.array(lower), np.array(upper)
        most_mask, least_mask = np.isfinite(hi_arr), np.isfinite(lo_arr)
        n_hi = int(most_mask.sum())
        least_indices = np.flatnonzero(least_mask)
        least_pos = {int(r): pos for pos, r in enumerate(least_indices)}
        A2 = vstack([A[most_mask], -A[least_mask]]).tocsr()
        b2 = np.r_[hi_arr[most_mask], -lo_arr[least_mask]]

        s, marg, new_basis, msg = _solve_lp(-value, A2, b2, lower_arr, upper_arr, prev_basis=getattr(self, "_last_basis", None))
        if s is None:
            raise SystemExit(f"no plan: {msg}")
        self._last_basis = new_basis

        # Extract unscaled dual shadow prices: value per 1 unit of item i at period t
        shadow = {}
        if marg is not None:
            for (i, t), ridx in balance_rows.items():
                pos = least_pos.get(ridx)
                if pos is not None:
                    raw = -float(marg[n_hi + pos])
                    if raw > 0.0:
                        shadow[(i, t)] = raw / size[i, t]

        goal, uses_out, guess = {}, defaultdict(float), {}
        for name, l in self.ladders.items():
            goal[name] = [
                l.start + sum((b - a) * (s[x[name][k][t]] if x[name][k][t] >= 0 else 0.0) for k, (a, b) in enumerate(span[name]))
                for t in range(T)
            ]
        # what the plan spends on each chain of ladders up to each period (see `play`)
        budget = {}
        for name in self.ladders:
            b = budget.setdefault(self._chain(name), [defaultdict(float) for _ in range(T)])
            for k in range(len(span[name])):
                for i, v in tot[name, k][0].items():
                    if v < 0:
                        done = 0.0
                        for t in range(T):
                            if x[name][k][t] >= 0:
                                done = s[x[name][k][t]]     # a season's levels stay paid for after it ends
                            b[t][i] += -v * done
        for (uname, r, t), v in use.items():
            if s[v] > 1e-6:
                uses_out[uname, r, t] += s[v]
        for t in range(T):
            p0, terms = gain[t]
            guess[days[t]] = p0 + sum(
                g * ((s[x[name][k][t]] if x[name][k][t] >= 0 else 0.0) - at)
                for name, k, g, at in terms
            )
        self.once.clear()
        self.once.update(dated)
        return {
            "days": days,
            "levels": goal,
            "budget": budget,
            "uses": dict(uses_out),
            "power": guess,
            "size": (n, len(hi_arr)),
            "stretch": max([s[v] for v in stretch.values()] + [0.0]),
            "status": msg,
            "shadow": shadow,
            "opened": opened,
            "loan": {(i, days[t]): s[v] * size[i, t] for (i, t), v in loan.items() if s[v] > 1e-6},
        }

    def spree(self):
        """Starting reference path: spend steadily to bootstrap the first linearization."""
        days = self.grid()
        uses = {}
        for name, u in self.uses.items():
            if not u.scaled:
                for i, v in u.flat.items():
                    n_need = max((s.cost.get(i, 0.0) for s in self.ladders["rank"].steps), default=0.0)
                    if n_need and v > 0:
                        uses[name, None, 0] = sum(s.cost.get(i, 0.0) for s in self.ladders["rank"].steps) / v
            else:
                for t in range(len(days)):
                    uses[name, None, t] = 1e3 * (days[t] - (days[t - 1] if t else self.first - 1))
        return {
            "days": days,
            "levels": {n: [len(l.steps)] * len(days) for n, l in self.ladders.items()},
            "uses": uses,
            "even": True,
        }

    def _chain(self, name):
        """The ladder this one goes on from: the one it opens behind that is paid with the same materials (relic levels and
        relic Season Levels); itself if there is none."""
        l = self.ladders[name]
        items = {i for s in l.steps for i in s.cost}
        for a in {a: None for s in l.steps for a, _ in s.needs}:
            if a != "rank" and a in self.ladders and any(i in s.cost for s in self.ladders[a].steps for i in items):
                return a
        return name

    def _alone(self, name):
        """Nothing else is paid with what this ladder costs, except ladders that open behind it: waiting gains nothing."""
        l = self.ladders[name]
        items = {i for s in l.steps for i, v in s.cost.items() if v > 0}
        if not l.strength or not items or any(i in u.cost for u in self.uses.values() for i in items):
            return False
        return all(
            other == name or not any(i in s.cost for s in o.steps for i in items) or any(a == name for s in o.steps for a, _ in s.needs)
            for other, o in self.ladders.items()
        )

    # ------------------------------------------------------------ play the plan back
    def _same_until(self, now):
        """The first day of `now` that may go differently from the run in `before`: (day, that run); the first day if all may."""
        old = self.before
        if old is None or any(old[k] != now[k] for k in ("account", "days", "even")) or old["levels"].keys() != now["levels"].keys():
            return self.first, old
        days, n = now["days"], len(now["days"])
        first = next((k for k in range(n) if old["uses"][k] != now["uses"][k] or old["goal"][k] != now["goal"][k]), n)
        for name, v in now["levels"].items():
            if v[:first] != old["levels"][name][:first]:
                first = next(k for k in range(first) if v[k] != old["levels"][name][k])
        day = self.first if first == 0 else days[first - 1] + 1
        # an area's gate and loot count from the day it is the next one
        for k, (a, b) in enumerate(zip(old["gates"], now["gates"])):
            if a != b:
                day = min(day, self.first if k <= self.ladders["region"].start else old["when"]["region"].get(k, day))
        # a use's gate counts from the day the plan first names it, or one it may stand in for
        moved = {u for u, x in now["runs"].items() if old["runs"].get(u) != x}
        if moved:
            moved |= {u for u, vs in self.versions.items() if moved & set(vs)}
            day = min(day, next((d for d, us in zip([self.first] + [d + 1 for d in days], now["uses"]) if any(q[0] in moved for q, _v in us)), day))
        return day, old

    def play(self, plan):
        """Whole levels, day by day, with exact stock, gate, and resetting cap checks."""
        days = plan["days"]
        if not hasattr(self, "_static"):
            self._static = ({name for name in self.ladders if self._alone(name)}, {name: self._chain(name) for name in self.ladders})
        alone, chain = self._static
        self.lucks = {n: _luck(n) for n, u in self.uses.items() if any(c != math.floor(c) for c in (u.cap_daily, u.cap_weekly, u.cap_monthly, u.cap_season, u.cap_once))}
        budget = plan.get("budget") or {}
        paid = defaultdict(float)
        have = defaultdict(float, self.have)
        came, spent = defaultdict(float, self.have), defaultdict(float)
        came.update(self.carry); states = {}
        used = defaultdict(lambda: defaultdict(float))      # use: day: times, what the plan chose to buy or spend
        lv = {n: l.start for n, l in self.ladders.items()}
        owed = defaultdict(float)                           # what the plan wants in the running period
        late = defaultdict(float, self.owed0)               # what it wanted before and could not do yet
        planned = defaultdict(dict)
        for (uname, r, q), v in plan["uses"].items():
            planned[q][uname, r] = planned[q].get((uname, r), 0.0) + v
        gather = [(uname, u) for uname, u in self.uses.items() if not u.scaled and u.cap_once <= 0 and any(i in self.materials and v > 0 for i, v in u.flat.items())]
        path, when = {}, defaultdict(dict)
        used_daily = defaultdict(float)
        used_weekly = defaultdict(float)
        used_monthly = defaultdict(float)
        used_season = defaultdict(float)
        used_once = defaultdict(float)
        group_used = defaultdict(float)
        used_weekly.update(self.u0["w"]); used_monthly.update(self.u0["m"]); used_season.update(self.u0["s"]); used_once.update(self.u0["o"]); group_used.update(self.u0["g"])
        self.strength.reset()
        t = 0
        # a period only counts what is there at its end, so a rank planned for the next one may be ready days before
        # the plan may own part of a rank; a whole one is taken as soon as it is begun, open and paid for
        rank_goal = [math.ceil(v - 1e-3) for v in plan["levels"]["rank"]]
        rank_goal = rank_goal[1:] + rank_goal[-1:]

        def add(d, k=1.0):
            for i, v in d.items():
                have[i] += v * k
                came[i] += v * k

        def pay(d, k=1.0):
            for i, v in d.items():
                have[i] -= v * k
                spent[i] += v * k

        wait, ver, pcache = {}, [0], {}
        ladders = self.ladders

        def pw(day):
            k = (ver[0], day, came.get("COUNT_premium", 0.0), came.get(4, 0.0), len(came))
            if k not in pcache:
                pcache.clear()
                pcache[k] = self.strength.power(lv, came, day)
            return pcache[k]

        def open_(name, day):
            w = wait.get(name)
            if w is not None:
                if w[0] is None:
                    if day < w[1]:
                        return None
                elif lv[w[0]] < w[1]:
                    return None
                del wait[name]
            l = ladders[name]
            if lv[name] >= len(l.steps):
                return None
            if l.season_start and day < l.season_start:
                return None
            if l.season_end and day > l.season_end:
                return None
            s = l.steps[lv[name]]
            if day < s.day:
                wait[name] = (None, s.day)
                return None
            for a, b in s.needs:
                if a in ladders and lv[a] < b:
                    wait[name] = (a, b)
                    return None
            if l.within and l.within in self.ladders and lv[name] >= lv[l.within]:
                return None
            for i, v in s.cost.items():
                if have[i] < v - 1e-9 * max(1.0, v):        # a whole piece added up from parts
                    return None
            if s.power and pw(day) < s.power:
                return None
            return s

        firsts = [(n_, l_) for n_, l_ in self.ladders.items() if l_.free or n_ == "rank"]
        claims, place = {}, {n_: k for k, n_ in enumerate(self.ladders)}         # item: what due upgrades need of it, (day due, ladder, amount)

        def _first_things(day):
            moved = True
            while moved:
                moved = False
                for name, l in firsts:
                    while lv[name] < len(l.steps):      # a rank that is open and paid for is taken, also ahead of the plan
                        s = open_(name, day)
                        if s is None:
                            break
                        pay(s.cost)
                        add(s.gives)
                        lv[name] += 1; ver[0] += 1
                        moved = True
                        when[name].setdefault(lv[name], day)

        marks, now, begin = {}, None, self.first
        if self.remember and not (budget or self.checking or self.snap_at or self.stop_day < self.last):
            now = dict(account=(self.first, self.last, dict(self.have), dict(lv), self.u0, self.carry, self.owed0, self.power0, self.strength.prefix, self.strength.who, self.exact, self.own),
                       days=list(days), even=bool(plan.get("even")), uses=[list(planned[k].items()) for k in range(len(days))], goal=rank_goal,
                       levels={n: list(plan["levels"][n]) for n in ladders if n in plan["levels"]}, gates=[(s.power, dict(s.gives)) for s in ladders["region"].steps], runs={n: (u.power, u.outrank) for n, u in self.uses.items() if u.power or u.outrank})
            until, old = self._same_until(now)
            begin = max((d for d in (old["marks"] if old else ()) if d <= until), default=self.first)
            if begin > self.first:
                marks.update((d, m) for d, m in old["marks"].items() if d <= begin)
                for box, was in zip((have, came, spent, used, lv, owed, late, when, used_weekly, used_monthly, used_season, used_once, group_used, paid, wait), marks[begin]["boxes"]):
                    box.clear()
                    box.update((k, v.copy()) if isinstance(v, dict) else (k, v) for k, v in was.items())
                self.strength.held, self.strength.key = marks[begin]["relics"]
                path.update((d, p) for d, p in old["path"].items() if d < begin)

        def _mark(day):
            marks[day] = dict(relics=(self.strength.held, self.strength.key), boxes=[
                {k: v.copy() if isinstance(v, dict) else v for k, v in box.items()}
                for box in (have, came, spent, used, lv, owed, late, when, used_weekly, used_monthly, used_season, used_once, group_used, paid, wait)])

        sums = {}

        def _flow_to(name, level):
            """What the levels up to `level` bring a day, summed once."""
            if (name, level) not in sums:
                got = defaultdict(float)
                for s in self.ladders[name].steps[:level]:
                    for i, v in s.flow.items():
                        got[i] += v
                sums[name, level] = got
            return sums[name, level]

        def _day_flow(day):
            out = defaultdict(float, self.base)
            for name, l in self.ladders.items():
                if l.season_end and day > l.season_end:
                    continue
                f = l.factor(lv) if l.factor else 1.0
                for i, v in _flow_to(name, lv[name]).items():
                    out[i] += v * f
            for i, f in self.flow_factor.items():
                out[i] *= f(lv)
            return out

        for day in range(begin, min(self.last, self.stop_day) + 1):
            if now and day > begin and (day - self.first) % self.MARKS == 0:
                _mark(day)
            while days[t] < day:
                t += 1
            lens = days[t] - (days[t - 1] if t else self.first - 1)
            wk = (day - 1) // 7
            mo = (day - 1) // 30
            used_daily.clear()
            if day == self.first:
                used_daily.update(self.u0.get("d", {}))     # done already on the morning the plan goes on from
            for when_paid, pays in self.awards:
                if when_paid == day:
                    add(pays(lv, path[day - 1]["power"] if day - 1 in path else self.power0))
            for (d, i), v in self.once.items():
                if d == day:
                    add({i: v})
            p_start = (days[t - 1] + 1) if t else self.first
            if day == p_start:
                # what the plan wants now comes first; what it could not do before gets what is left
                for k in [k for k, v in late.items() if abs(v) <= 1e-9]:
                    del late[k]
                for k, v in owed.items():
                    if abs(v) > 1e-9:
                        late[k] += v
                owed.clear()
                for (uname, r), v in planned.get(t, {}).items():
                    if (uname, r) in late:              # parts of one wish on several days add up to whole ones
                        part = late[uname, r] - _wanted(late[uname, r])
                        late[uname, r] -= part
                        v += part
                    owed[uname, r] += v
            claims.clear()

            def _due(name, k):
                """The day (its place in the plan) on which the plan wants step `k` of a ladder."""
                q, levels = t, plan["levels"][name]
                while q > 0 and math.floor(levels[q - 1] + 1e-3) > k:
                    q -= 1
                return q

            def _claim():
                """Whose the materials are: every upgrade that is due and lacks nothing else claims what it costs."""
                claims.clear()
                if not self.own:
                    return
                for at, (name, l) in enumerate(self.ladders.items()):
                    if l.free or name in self.pools or (l.season_start and day < l.season_start) or (l.season_end and day > l.season_end):
                        continue
                    top = min(rank_goal[t] if name == "rank" else math.floor(plan["levels"][name][t] + 1e-3), len(l.steps))
                    for k in range(lv[name], top):
                        s = l.steps[k]
                        if day < s.day or any(a in ladders and lv[a] < b for a, b in s.needs) or (l.within and l.within in self.ladders and k >= lv[l.within]):
                            break
                        q = _due(name, k)
                        for i, v in s.cost.items():
                            claims.setdefault(i, []).append((q, at, v))
                for x in claims.values():
                    x.sort(key=lambda y: y[:2])

            def _claimed(i, q, at):
                """What upgrades due before `q` (the same day: of an earlier ladder) still need of an item."""
                return sum(v for a, b, v in claims.get(i, ()) if (a, b) < (q, at))

            def _helps(u):
                """The first due upgrade a use helps: one that lacks something the use gives."""
                best = (math.inf, math.inf)
                for i in [*u.scaled, *u.flat]:
                    total = 0.0
                    for a, b, v in claims.get(i, ()):
                        if (a, b) >= best:
                            break
                        total += v
                        if total > have[i]:
                            best = (a, b)
                            break
                return best

            upgrades_first = [self.exact]

            def _drain_uses(owed):
                """Do what can be done of `owed` {(use, rank or None): times}."""
                did_use = False
                for (uname, r) in sorted([q for q, v in owed.items() if v > 1e-9], key=lambda k: k[1] or 0):
                    u = self.uses.get(uname)
                    if u is None:
                        continue
                    # the same run at the same price: the last version that is open
                    made = uname
                    named = self.exact and uname in self.versions.get(uname, ()) and u.start_day <= day <= u.end_day \
                        and not (u.until_region > 0 and lv.get("region", 0) >= u.until_region) and not (u.until_rank > 0 and lv.get("rank", 0) >= u.until_rank) \
                        and all(lv[a] >= b for a, b in u.needs) and u.strong(lv.get("rank", 0), lambda: pw(day))
                    if upgrades_first[0] and uname in self.versions and not named and u.start_day <= day <= u.end_day \
                            and not (u.until_region > 0 and lv.get("region", 0) >= u.until_region) and not (u.until_rank > 0 and lv.get("rank", 0) >= u.until_rank):
                        continue                # not open yet, but it may be after this evening's upgrades: an older one only once nothing moves any more
                    if uname in self.versions and not named:
                        made = next((v for v in reversed(self.versions[uname]) if all(lv[a] >= b for a, b in self.uses[v].needs) and self.uses[v].strong(lv.get("rank", 0), lambda: pw(day))), uname)
                        u = self.uses[made]
                    if day < u.start_day or day > u.end_day:
                        continue
                    if u.until_region > 0 and lv.get("region", 0) >= u.until_region:
                        continue
                    if u.until_rank > 0 and lv.get("rank", 0) >= u.until_rank:
                        continue
                    if any(lv[a] < b for a, b in u.needs if a in self.ladders):
                        continue
                    if not u.strong(lv.get("rank", 0), lambda: pw(day)):
                        continue
                    kept = not any(isinstance(self.hold.get(i), (int, float)) or i in self.max_stock for i in u.cost)
                    if kept and r and lv["rank"] < r:
                        continue
                    if plan.get("even") and u.scaled and u.cost:
                        first_cost = next(iter(u.cost.items()))
                        owed[uname, r] = min(owed[uname, r], self.base.get(first_cost[0], 1e9) / 4 / max(first_cost[1], 1e-9))
                    of = _helps(u) if claims else (0, 0)
                    luck = self.lucks.get(uname, 0.0)
                    caps = [_wanted(owed[uname, r])] + [_whole(max(0.0, have[i] - (_claimed(i, *of) if claims else 0.0)) / c) for i, c in u.cost.items() if c > 0]
                    if u.cap_daily > 0:
                        caps.append(max(0.0, _offered(u.cap_daily, luck, day) - used_daily[uname]))
                    if u.cap_weekly > 0:
                        caps.append(max(0.0, _offered(u.cap_weekly, luck, wk) - used_weekly[uname, wk]))
                    if u.cap_monthly > 0:
                        caps.append(max(0.0, _offered(u.cap_monthly, luck, mo) - used_monthly[uname, mo]))
                    if u.cap_season > 0:
                        caps.append(max(0.0, _offered(u.cap_season, luck, u.season_id) - used_season[uname, u.season_id]))
                    if u.cap_once > 0:
                        caps.append(max(0.0, _offered(u.cap_once, luck, 0) - used_once[uname]))
                    if u.group_cap:
                        period = u.group_period or self.group_caps.get(u.group_cap, ("monthly", 0.0))[0]
                        limit = u.group_limit if u.group_limit > 0 else self.group_caps.get(u.group_cap, ("monthly", 0.0))[1]
                        if limit > 0:
                            gkey = day if period == "daily" else wk if period == "weekly" else mo if period == "monthly" else u.season_id if period == "season" else 0
                            caps.append(_whole(max(0.0, limit - group_used[u.group_cap, gkey]) / u.group_weight))
                    k = float(min(caps))
                    if k <= 1e-9:
                        continue
                    pay(u.cost, k)
                    add({i: v * self.mult[lv["rank"]] for i, v in u.scaled.items()}, k)
                    add(u.flat, k)
                    for name, (sc, fl) in u.pact.items():
                        more = PACT[name][int(lv.get("astral", 0))]
                        if more:
                            add({i: v * self.mult[lv["rank"]] for i, v in sc.items()}, k * more)
                            add(fl, k * more)
                    owed[uname, r] -= k
                    used_daily[uname] += k
                    used[made][day] += k
                    used_weekly[uname, wk] += k
                    used_monthly[uname, mo] += k
                    used_season[uname, u.season_id] += k
                    used_once[uname] += k
                    if u.group_cap:
                        period = u.group_period or self.group_caps.get(u.group_cap, ("monthly", 0.0))[0]
                        gkey = day if period == "daily" else wk if period == "weekly" else mo if period == "monthly" else u.season_id if period == "season" else 0
                        group_used[u.group_cap, gkey] += k * u.group_weight
                    did_use = True
                return did_use

            def _for_rank():
                """What a rank that is due still asks for, gathered before anything else. Is anything still missing?"""
                need = defaultdict(float)
                for s in self.ladders["rank"].steps[lv["rank"]:rank_goal[t]]:
                    for i, v in s.cost.items():
                        if i in self.materials:
                            need[i] += v
                if all(have[i] >= v for i, v in need.items()):
                    return False
                for uname, u in gather:
                    n_ = max(((need[i] - have[i]) / v for i, v in u.flat.items() if v > 0 and need.get(i, 0.0) > have[i]), default=0.0)
                    if n_ > 0:
                        n_ = math.ceil(n_ - 1e-9)
                        want = {(uname, None): n_}
                        _drain_uses(want)
                        done = n_ - want[uname, None]
                        for q in (owed, late):          # the plan may have asked for the same gathering
                            less = min(done, q.get((uname, None), 0.0))
                            if less > 0:
                                q[uname, None] -= less
                                done -= less
                return True

            # The Bed and the Carts fill hour by hour: what is in reach is taken first, so a new statue raises the hours after it
            # and a rank whose materials are gathered in the morning lifts its level limit for the rest of the day
            seen, missing = None, True
            for _ in range(BED_HOURS):
                missing = missing and _for_rank()
                _first_things(day)
                if lv != seen:
                    seen, hour, missing = dict(lv), _day_flow(day), True
                add(hour, 1.0 / BED_HOURS)
            _for_rank()

            def in_budget(name):
                """The plan may own 40% of fifteen levels. Whole levels are bought in order for the same materials."""
                l, b = self.ladders[name], budget.get(chain[name])
                if name == "rank" or not b or lv[name] >= len(l.steps):
                    return False
                cost = l.steps[lv[name]].cost
                return bool(cost) and all(paid[chain[name], i] + v <= b[t].get(i, 0.0) * (1 + 1e-6) for i, v in cost.items())

            def _advance_ladders():
                moved = True
                while moved:
                    moved = False
                    for name, l in self.ladders.items():
                        top = len(l.steps) if l.free else rank_goal[t] if name == "rank" else math.floor(plan["levels"][name][t] + 1e-3)
                        if name in self.pools:
                            top = min(len(l.steps), math.floor(sum(plan["levels"][q][t] - (lv[q] if q != name else 0) for q in self.pools[name]) + 1e-3))
                        while lv[name] < top or (name in alone and lv[name] < len(l.steps)) or in_budget(name):
                            s = open_(name, day)
                            if s is None:
                                break
                            if self.own:
                                q = _due(name, lv[name])
                                if any(have[i] - _claimed(i, q, place[name]) < v - 1e-9 * max(1.0, v) for i, v in s.cost.items()):
                                    break
                            pay(s.cost)
                            for i, v in s.cost.items():
                                paid[chain[name], i] += v
                            add(s.gives)
                            lv[name] += 1; ver[0] += 1
                            moved = True
                            when[name].setdefault(lv[name], day)
                            if self.own:
                                _claim()

            def _promote_rank_only():
                did_r = False
                if "rank" in self.ladders:
                    l_rk = self.ladders["rank"]
                    top_rk = len(l_rk.steps)
                    while lv["rank"] < top_rk:
                        s_rk = open_("rank", day)
                        if s_rk is None:
                            break
                        pay(s_rk.cost)
                        add(s_rk.gives)
                        lv["rank"] += 1; ver[0] += 1
                        did_r = True
                        when["rank"].setdefault(lv["rank"], day)
                return did_r

            def _rollover_frontier_owed():
                # If a frontier use was scheduled in a coarse period and region already advanced past until_region,
                # roll its remaining owed count forward onto the currently active frontier use of the same cost.
                for q in (late, owed):
                    for (uname, r), rem_v in list(q.items()):
                        if rem_v <= 1e-9:
                            continue
                        u = self.uses.get(uname)
                        if u is None or u.until_region <= 0 or lv.get("region", 0) < u.until_region:
                            continue
                        for cand_name, cand_u in self.uses.items():
                            if (
                                cand_u.until_region != u.until_region
                                and cand_u.cost == u.cost
                                and (cand_u.until_region == 0 or lv.get("region", 0) < cand_u.until_region)
                                and (cand_u.until_region > u.until_region or cand_u.until_region == 0)
                            ):
                                if not any(lv[a] < b for a, b in cand_u.needs if a in self.ladders):
                                    owed[cand_name, r] += rem_v
                                    q[uname, r] = 0.0
                                    break

            def _drain_all():
                did = _drain_uses(owed)
                return _drain_uses(late) or did

            _promote_rank_only()
            _claim()
            for _ in range(4):
                if not _drain_all():
                    break
                _first_things(day)
            _advance_ladders()
            _rollover_frontier_owed()
            # what comes back from a purchase the same evening is spent the same evening: again until nothing moves (`exact`), else once
            for _again in range(16 if self.exact else 1):
                if _again == 8:
                    upgrades_first[0] = False
                # Drain any residual TP_GROSS produced by sub-day owed rounding before hold["TP_GROSS"]=0 clips it
                if have.get("TP_GROSS", 0.0) > 1e-9:
                    for uname in sorted(k for k in self.uses if k.startswith("tp tax band ")):
                        u = self.uses[uname]
                        surplus = have.get("TP_GROSS", 0.0)
                        if surplus <= 1e-9:
                            break
                        k_lim = surplus
                        if u.cap_monthly > 0:
                            k_lim = min(k_lim, max(0.0, u.cap_monthly - used_monthly[uname, mo]))
                        if k_lim > 1e-9:
                            pay(u.cost, k_lim)
                            add(u.flat, k_lim)
                            used_monthly[uname, mo] += k_lim
                            used[uname][day] += k_lim
                # Auto-spend any reserve-capped items if configured
                for r_item, r_cap in [*self.max_stock.items(), *((i, 0.0) for i in sorted(self.counted, key=str))]:
                    surplus = have[r_item] - float(r_cap)
                    if surplus <= 1e-6:
                        continue
                    best_u = None
                    for uname, u in self.uses.items():
                        if u.cost == {r_item: 1.0} and not u.cap_daily and not u.cap_weekly and not u.cap_monthly and not u.cap_once and not (u.group_cap and u.group_limit > 0):
                            if day < u.start_day or day > u.end_day:
                                continue
                            if u.until_region > 0 and lv.get("region", 0) >= u.until_region:
                                continue
                            if any(lv[a] < b for a, b in u.needs if a in self.ladders):
                                continue
                            if best_u is None or (u.until_region > 0 and best_u.until_region == 0):
                                best_u = u
                    if best_u is not None:
                        pay(best_u.cost, surplus)
                        add({i: v * self.mult[lv["rank"]] for i, v in best_u.scaled.items()}, surplus)
                        add(best_u.flat, surplus)
                # Re-drain multi-hop uses (e.g. fruit -> bingo task -> bingo board -> wheel of destiny) after promotions
                any_post = False
                for _ in range(4):
                    if _drain_all():
                        any_post = True
                        _first_things(day)
                    else:
                        break
                before = ver[0]
                if any_post or self.exact:          # what the last sale or refund pays for is taken the same evening too
                    _advance_ladders()
                if not any_post and ver[0] == before:
                    if upgrades_first[0]:
                        upgrades_first[0] = False
                        continue
                    break
            for i, cap in self.hold.items():
                have[i] = min(have[i], cap if isinstance(cap, (int, float)) else cap[lv["rank"]])
            if self.checking: self.check(day, lv, have, used_daily, used_weekly, used_monthly, used_once, wk, mo)
            for i, need in self.tutors.items():     # the badges a new class can use are those drawn from here on
                if lv.get("region", 0) >= need:
                    came.setdefault(f"TUTOR_{i}", 10 * lv.get("prayer", 0))
            path[day] = {"levels": dict(lv), "passive": dict(came), "have": dict(have)}
            path[day]["power"] = self.strength.power(lv, came, day)
            if day in self.snap_at:
                states[day] = dict(lv=dict(lv), have=dict(have), carry=dict(came), owed=_waiting(late, owed),
                                   u0=dict(w={k: v for k, v in used_weekly.items() if v}, m={k: v for k, v in used_monthly.items() if v}, s=dict(used_season), o=dict(used_once), g=dict(group_used)),
                                   h=(self.strength.held, self.strength.key), power=path[day]["power"])
        if now:
            self.before = dict(now, marks=marks, when={"region": dict(when.get("region", {}))}, path=dict(path))
        return {"path": path, "when": when, "came": came, "spent": spent, "used": used, "states": states}

    def check(self, day, lv, have, used_daily=None, used_weekly=None, used_monthly=None, used_once=None, wk=0, mo=0):
        """Independent invariant check: no negative stock, no gate crossed, no resetting cap exceeded."""
        for i, v in have.items():
            if v < -1e-6 * max(1.0, abs(v)):
                raise AssertionError(f"day {day}: {i} at {v}")
        for name, l in self.ladders.items():
            for s in l.steps[l.start:lv[name]]:
                if s.day > day or any(lv[a] < b for a, b in s.needs if a in self.ladders):
                    raise AssertionError(f"day {day}: {name} {lv[name]} past a gate")
            if l.within and l.within in self.ladders and lv[name] > max(lv[l.within], l.start):
                raise AssertionError(f"day {day}: {name} above {l.within}")
        if used_daily is not None:
            for uname, u in self.uses.items():
                if u.cap_daily > 0 and used_daily[uname] > math.ceil(u.cap_daily) + 1e-6:
                    raise AssertionError(f"day {day}: {uname} exceeded daily cap {used_daily[uname]} > {u.cap_daily}")
                if u.cap_weekly > 0 and used_weekly[uname, wk] > math.ceil(u.cap_weekly) + 1e-6:
                    raise AssertionError(f"day {day}: {uname} exceeded weekly cap")
                if u.cap_monthly > 0 and used_monthly[uname, mo] > math.ceil(u.cap_monthly) + 1e-6:
                    raise AssertionError(f"day {day}: {uname} exceeded monthly cap")
                if u.cap_once > 0 and used_once[uname] > math.ceil(u.cap_once) + 1e-6:
                    raise AssertionError(f"day {day}: {uname} exceeded lifetime cap")

    def score(self, run):
        """Judged on every day played, never on the solver's dates: plans made on different grids compare."""
        def lp(d):
            return math.log(max(run["path"][d]["power"], 1.0))

        days = range(self.first, self.last + 1)
        aimed = sum(w * lp(d) for d, w in self.targets.items() if self.first <= d <= self.last)
        return aimed + self.every_day * sum(lp(d) for d in days) / len(days)
