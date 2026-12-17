# How the systems overlap (from client tables; server effects unverified)

## Resource flow (what feeds what)
| Resource | Comes from | Spent on |
|---|---|---|
| Rolla (item 1) | Cart (1000/h base), Rolla realm, daily task rules | Rank promotion (600 at Blackiron1 up to 297,000 at Saint1), treasure levels (3.8M total to level 25), treasure bless |
| Chrono Sand (41400) | Cart, Sand realm | Treasure levels (4,500 total through level 25; later levels use item 41402) |
| Rare Chrono Sand (41401) | Moment Sand mine only (2 a hit, 30 on break, rank-scaled) | Treasure bless levels (3,200 at bless 1, growing) |
| Raw / Refined Ore | Cart, Ore realm | Rank materials and upgrades (not traced here) |
| Battle Essence | Cart, Battle Essence realm | Not traced |
| Dawnium (2) | Daily tasks 170/day, weekly 190, arena up to 200/day | Shop, battle pass levels, tools, Temporal Crystal (400) |
| Stamina (57) | Auto-regen 5/hour, cap 300 (60 h to fill); Bed station; shops and gifts | Map actions (costs live in entity files, not decoded) |
| Rank materials | Bellflower 40500, Copper Rose 40501, Ocean's Tear 40502 plus a boss-type 43xxx item | Rank promotion |
| Treasure shards (63xxx) | Chests, shops, arena (partial paths) | Treasure stars |

## Rank (TbPlayerSubRankInfo, 40 ranks)
- Level cap rises 10 per rank: Norank 10, Blackiron1 20 ... Saint1 140.
- Each promotion costs Rolla plus 5 of a 43xxx drop plus 20 to 50 of a flower or tear item. Example: Bronze1 = 20,000 Rolla, 5 Mantis Scythe, 40 Bellflower.
- Rank also: multiplies Material Realm yields (x1.6 at Blackiron1, x3.35 at Bronze1, x10 at Gold1), lifts pet level cap, and from Silver1 adds treasure and pet "bless" props.
- So a rank promotion is the biggest single multiplier on realm income. The binding cost is the 43xxx item, which I haven't traced to a source.

## Treasures
- Level costs: Chrono Sand + Rolla per level (level 2: 1,000 sand + 1,800 Rolla; level 25: 14,000 of item 41402 + 630,000 Rolla).
- Stars (Gold quality, shards needed per step): 60, 120, 240, 420, 660, 960, then 960 or 1,320 special plus a quality item at star 6. Whether the row is the cost to leave that star is my reading, unverified.
- Idle treasures only use stars (x1.0 up to x4.0 at star 6); level only raises battle stats.
- Bless (Silver to Godtouched, 18 levels) costs Rare Chrono Sand + Rolla.

## Auction hall (player to player)
- 720 listable goods: 657 equipment-style items at a 100 floor, 63 cooking recipes at 100 to 1,200.
- Price steps: +10 up to 1,000, then +50, +100, +200, +500.
- Seller money is item 2 (Dawnium) and buyer money item 15 (Luminium), per the settings. Which side pays which is my reading.
- Tax on Dawnium income: 10% up to 5,000, 20% to 20,000, 30% above (5%, 12%, 20% with the privilege item 330).
- Auction lasts 6 hours, 4 booths (+4 extra), 30-minute protection, listings held 30 days.
- The 100 floor is a minimum, not a market value.

## Stamina
- Item 57: regen 5 per hour (boosted by HangUpTiliAddPercent), max 300, overflow counted during hang-up.
- Sources of that boost: Vitality Elixir treasure (61311) and similar.
- Consumers: map actions (kill monsters, touch objects). Costs are in entity component files, which are not decoded yet.

## Gaps
- Entity component files (stamina costs per action).
- Where 43xxx rank items drop.
- Shop refresh cycles.
- Whether auction currencies are as read.
