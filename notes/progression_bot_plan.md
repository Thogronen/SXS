# Progression "bot": goal and plan (from the user, 2026-12-16)

A simulated player inside our own model. It never touches the real game (project rule).

## Goal
Clear the game by itself, optimally: push ahead as early as real stats allow, spend what is needed for that,
and keep stocked what is needed in time for end-of-season rewards and events. Loot may be assumed.

## Pieces, in order
1. Battle check: the user's real stats, gear, skills, partners and relics against the actual next fight
   (stage 102 story fight, stage 1293 Cyclopean Geocrusher, ...), monsters at the region's level.
   Calibrate on a fight already done before trusting "you can beat this early".
2. Gear and upgrade ranking: which change gives the most per cost. Comparing owned gear comes first.
3. Progression loop: income (stamina, loot assumptions), costs, region gates, level and rank;
   pick the next action, fight, repeat.
4. Reserves: per season, what to hold back for rewards and events, and by when. Event dates and
   rewards may be server-side; mark every such number as assumed.

## Where to start
`scripts\battle_sim.py` (and `companions.py`, `grid_sim.py`), `notes\region_requirements.md`,
`notes\progression.md`, `notes\stamina_budget.md`, `notes\farming.md`, `notes\battle_sim.md`, `notes\facts.md`.

## Needed from the user
Full attribute page; worn and spare gear; skills with levels; partners; one or two recent hard fights
(who, how long, health left). Where they are: just cleared Cinder Ridge V.
