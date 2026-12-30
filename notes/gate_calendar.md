# Progression gates, over one run from day 1

Written by `python scripts\gate_calendar.py`. A standard account with the monthly pass. The days are what
the planner does today, which is not yet the best it could do: nothing in it rushes a gate.

## Rank advancement

| Day | Rank | Level | Held back by | Skill / gear / Fantomon / relic caps |
|---|---|---|---|---|
| 1 | Apprentice I | 22 | nothing for more than a day | 20 / 40 / 20 / 2 |
| 1 | Apprentice II | 22 | nothing for more than a day | 30 / 40 / 30 / 3 |
| 2 | Apprentice III | 34 | level | 40 / 40 / 40 / 4 |
| 4 | Elite I | 43 | the date (ready 1 days before) | 50 / 70 / 50 / 5 |
| 6 | Elite II | 52 | level | 60 / 70 / 60 / 6 |
| 8 | Elite III | 60 | level | 70 / 70 / 70 / 7 |
| 12 | Expert I | 72 | the date (ready 1 days before) | 80 / 100 / 80 / 8 |
| 16 | Expert II | 81 | level | 90 / 100 / 90 / 9 |
| 20 | Expert III | 91 | level | 100 / 100 / 100 / 10 |
| 47 | Champion I | 100 | the date | 110 / 130 / 110 / 11 |
| 55 | Champion II | 112 | Rolla | 120 / 130 / 120 / 12 |
| 61 | Champion III | 122 | Rolla | 130 / 130 / 130 / 13 |
| 114 | Master I | 130 | the date (ready 23 days before) | 140 / 160 / 140 / 14 |
| 121 | Master II | 141 | level, Rolla | 150 / 160 / 150 / 15 |
| 130 | Master III | 152 | Rolla | 160 / 160 / 160 / 16 |
| 215 | Paragon I | 160 | the date | 170 / 190 / 170 / 17 |
| 241 | Paragon II | 170 | level | 180 / 190 / 180 / 18 |
| 252 | Paragon III | 180 | level | 190 / 190 / 190 / 19 |
| 316 | Saint I | 190 | the date (ready 41 days before) | 200 / 220 / 200 / 20 |
| 353 | Saint II | 200 | level, Rolla | 210 / 220 / 210 / 21 |
| 399 | Saint III | 210 | level | 220 / 220 / 220 / 22 |

## New maps

| Day | Map |
|---|---|
| 1 | Originisle |
| 1 | Verdantglade |
| 4 | Cinder Ridge |
| 12 | Aqualis |
| 47 | Loong Haven |
| 114 | Aethyris |
| 235 | Harpadia |

## Features opening

| Day | Feature | Condition in the tables |
|---|---|---|
| 1 | Daily tasks | player level >= 14 |
| 1 | Demon Battlefield 1 | ((map 11 (Verdantglade) condition (no region) AND map 11 (Verdantglade) region 5 at 100%)) |
| 1 | Dungeons | map 11 (Verdantglade) region 5 |
| 1 | Guild | player level >= 15 |
| 1 | Material Realms | player rank >= Apprentice I |
| 2 | Automatic map actions | player level >= 25 |
| 2 + | Demon invasion | (player level >= 10 AND {"Day": 2, "Op": ">="}) |
| 2 + | Void Fissure | (player rank >= Apprentice I AND {"Day": 2, "Op": ">="}) |
| 3 | Arena | map 11 (Verdantglade) region 54 at 100% |
| 3 | Home visits | player level >= 38 |
| 4 + | Demon Battlefield 2 | ((map 12 (Cinder Ridge) condition (no region) AND player rank >= Elite I AND {"EntryIndex": 1})) |
| 7 | Team challenge | (map 12 (Cinder Ridge) region 1 at 100% AND {"Day": 7, "Op": ">="}) |
| 12 + | Demon Battlefield 3 | ((map 13 (Aqualis) condition (no region) AND player rank >= Expert I AND {"EntryIndex": 2})) |
| 12 | Guild war | server rank >= Silver + 0 days |
| 24 | Free class choice | player level >= 100 |
| 24 | Gem merging | (player level >= 100) |
| 24 | Gem sockets | (player level >= 100) |
| 47 + | Demon Battlefield 4 | ((map 14 (Loong Haven) condition (no region) AND player rank >= Champion I AND {"EntryIndex": 3})) |
| 47 | Domain team challenge | (map 12 (Cinder Ridge) region 1 at 100% AND server rank >= Gold + 0 days) |
| 47 | Quick mop-up | map 14 (Loong Haven) condition (no region) |
| 65 | Joint Strike | map 14 (Loong Haven) region 55 |
| 114 | 2v2 team challenge | (server rank >= Saint + 0 days) |
| ? | Companion adventures | ({"Rank": "Saint", "Days": 0, "NeedUnlock": true} AND story FirstMeetWeiLan played >= 1x) |
| ? | Trading | counter 4020 >= 1 |

`+`: a story step or counter is also needed, which the planner does not follow. `?`: nothing in it can be dated.

## Income a day, between the rank eras

| Material | Days 1-11 | 12-46 | 47-113 | 114-214 | 215-315 | 316-399 |
|---|---|---|---|---|---|---|
| Rolla | 156.1k | 244.4k | 381.3k | 528.1k | 1427.1k | 2370.9k |
| Dawnium | 2.1k | 2.3k | 3.0k | 3.1k | 2.8k | 2.9k |
| Guild Token | 3.2k | 3.4k | 3.3k | 3.3k | 3.3k | 3.3k |
| Battle Essence | 25.8k | 38.6k | 55.2k | 80.9k | 177.7k | 91.7k |
| Raw Ore | 38.5k | 65.7k | 85.9k | 138.8k | 174.3k | 231.9k |
| Chrono Sand (basic) | 18.1k | 43.6k | 61.5k | 151.4k | 131.7k | 217.1k |
| Treats | 742 | 1.5k | 2.4k | 3.7k | 4.0k | 4.2k |
| Stellatie | 41 | 19 | 13 | 15 | 15 | 18 |
