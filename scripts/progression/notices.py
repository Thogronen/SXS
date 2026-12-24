"""Event & threshold notices (M5): only what is not already on today's lists, unless it is lost today. Wording is in words.py."""
import csv
import os
from dataclasses import dataclass
from typing import List, Optional, Set
from .state import State
from .words import ERAS, EVENTS, say, when

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EVENT_CSV = os.path.join(ROOT, "data", "event_schedule.csv")
RESET_HOUR = 8            # T: TbGameSettings.DailyResetTime; server-day events start then


@dataclass
class Notice:
    tone: str          # "red" (lost if skipped today), "yellow" (holds plan back), "blue" (info)
    text: str
    how: str
    ends: str = ""
    source: str = "T"
    topic: str = ""    # same ids as steps / today_list, used to drop repeats
    ends_day: Optional[int] = None
    ends_hour: Optional[int] = None


def load_events() -> List[dict]:
    """Server-day events that have an in-game name: [{type, name, start, end}], hours counted from 00:00 of server day 1.

    The client adds DaysSinceServerStart to the opening day's 08:00 (TbActivityInfo + TimeUtils.GetDailyResetTimeFromDateWithOffset),
    so row value N is server day N + 1. Rows with a calendar date group, no duration, or another function (returning players) are skipped."""
    if not os.path.exists(EVENT_CSV):
        return []
    out, seen = [], set()
    with open(EVENT_CSV, encoding="utf-8") as f:
        for ev in csv.DictReader(f):
            kind = ev.get("ActivityType") or ""
            dur = int(ev.get("DurationHours") or 0)
            if kind not in EVENTS or ev.get("FunctionType") != kind or dur <= 0 or not ev.get("StartDate") or ev.get("FixedStartDateGroupId") != "0":
                continue
            start = int(ev.get("DaysSinceServerStart") or 0) * 24 + RESET_HOUR
            if (kind, start) not in seen:
                seen.add((kind, start))
                out.append(dict(type=kind, name=EVENTS[kind], start=start, end=start + dur))
    return sorted(out, key=lambda e: e["start"])


def _can_trade(s: State) -> bool:
    return s.level >= 40      # T: Trade gate, player level 40


def generate_notices(s: State, already_shown: Set[str] | None = None, server_day_override: int | None = None) -> List[Notice]:
    """`already_shown` holds the ids of today's steps and list; notices on those topics are dropped unless red."""
    shown = set(already_shown or ())
    day = server_day_override if server_day_override is not None else s.day
    now = (day - 1) * 24 + s.hour
    out: List[Notice] = []

    # Bed: not when the level cap is reached, because claiming then wastes the XP and there is nothing to do about it
    if s.bed_cap_xp > 0 and s.bed_xp >= 0.8 * s.bed_cap_xp and not s.at_level_cap:
        out.append(Notice("yellow", say("notice.bed", pct=int(100 * s.bed_xp / s.bed_cap_xp)), say("notice.bed.how"), topic="bed"))

    for era_day, era in ERAS:
        left = era_day - day
        if 0 < left <= 3:
            out.append(Notice("red" if left == 1 else "yellow", say("notice.era", era=era, when=when(left)),
                              say("notice.era.sell" if _can_trade(s) else "notice.era.tools"),
                              ends=f"day {era_day}", topic="era", ends_day=era_day))

    for ev in load_events():
        end_day, end_hour = ev["end"] // 24 + 1, ev["end"] % 24
        ends = f"day {end_day} {end_hour:02d}:00"
        if 0 < ev["end"] - now <= 24:
            out.append(Notice("red", say("notice.end", event=ev["name"], time=f"{end_hour:02d}:00"),
                              say(f"event.{ev['type']}"), ends=ends, topic=ev["type"], ends_day=end_day, ends_hour=end_hour))
        elif 0 <= now - ev["start"] < 24:
            out.append(Notice("blue", say("notice.start", event=ev["name"]), say("notice.start.how"), ends=ends,
                              topic=ev["type"], ends_day=end_day, ends_hour=end_hour))

    order = {"red": 0, "yellow": 1, "blue": 2}
    return sorted((n for n in out if n.tone == "red" or n.topic not in shown), key=lambda n: order[n.tone])[:8]
