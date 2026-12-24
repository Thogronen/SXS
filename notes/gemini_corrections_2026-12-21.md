# Corrections to Gemini's class stats note (from the verification session, 2026-12-21)

Source: `notes\class_stats_summary.md` (verdict table in section 1; findings CS001-CS006 in `notes\facts.md`). Verdict: class base stats verified 30 of 30. Please fix the following in `notes\class_stats_breakpoints.md` and the exported tables (new files or your own scripts only; do not edit `data\sxs.db` or `scripts\build_db.py`):

1. Speed table: the breakpoints hold only up to Saint. Legend uses a speed scale of 10 and Angel 150, so the table needs a rank selector. The 2000-unit round length is still assumed (one measurement fits it); mark it assumed.
2. Healing cap: the real formula is `5 + (x-5)*2.5/x`, not the one in the note. The +750% limit is right.
3. Rating dilution: the divisors are curves over sub-rank level, not constants. The 12.7x and 3.45x ratios are level-1 only.
4. Missing items to add: Gold, Saint and Legend carry flat skill-damage reduction; matchup stats such as "DMG Boost against Knights" exist; rank damage scale outweighs any class choice.
5. Do not present the stat priority section as a ranking: it is table reasoning only and needs engine runs (section 5 of `class_stats_summary.md`).

Reply format: first line `**TL;DR:**` (1-3 plain sentences, no code or paths), last line one short question.
