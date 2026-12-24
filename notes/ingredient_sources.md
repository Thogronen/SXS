# Where cooking ingredients come from (table decode, 2026-12-20)

Data: `data\ingredient_gather_rules.csv` (all gather rules per map group). Tags: T table-verified, I inference, U unknown. Map-group names beyond 11 Verdantglade, 12 Cinder Ridge, 13 Aqualis are not resolved here.

## Four routes (T)
1. **Gather nodes, one rule family per map group** (`TbRewardRuleInfo` 170, 171, 210, 211, 212, each with one row per map group 11, 12, 13, 14, 17, 19, 21, 23). Rules 170/171 give one fixed basic item (e.g. Cinder Ridge: Mushroom x1.5 / x2.5 average), rule 210 a pair (70% a x4 item, 30% a x2 item), rule 211 a pair (70% x2 / 30% x1), rule 212 a pair (70% x2 / 30% x1). **No table references these rule ids**: the node-to-rule link sits in client entity files (not decoded), so which object type in the world uses 210/211/212 is I (they are the map-wide gather rules, one rule family per region), and node counts and respawn are U.
   Cinder Ridge (group 12): 210 Prickle Pear x4 / Thorn Pear x2; 211 Chestnut x2 (70%) / **Ferrous Chestnut x1 (30%)**; 212 **Oasis Star x2 (70%)** / Oasis Nova x1 (30%); 170/171 Mushroom.
   Aqualis (13): 210 Aqua Dancer x4 / Dancing Leaf x2; 211 Petal Fish / Fresh Petal Fish; 212 Octopus / Tidal Octopus; 170/171 Green Grains.
2. **Monster drops** (`TbMonsterRewardInfo` rules 1200, 1201): only monsters 3206 and 3251 drop meats (Raw 8600 : Tender 1200 : Prime 180 : Exquisite 20 weight) and 3253 drops Mushroom (rule 1201). That is the Prime Meat source; plus the merge chain 3 Raw -> Tender -> Prime -> Exquisite.
3. **Commissions** (daily Delegate tasks): reward rule 3150-3157 is a one-pick pool per region of 9-12 ingredients, with weights (e.g. rule 3151 = Cinder Ridge: Butter 4500, Salted Butter 2000, Skimmed Butter 500, ... per 30,500; counts 1-8). Only some commission categories carry it: categories 5101, 5201, 5301, 5401 and 5601 (31, 43, 31, 28, 15 rows = 148). So ingredient commissions are one category per region.
4. **Shops**: a region shop sells each ingredient for the region currency (Cinder Ridge shop 123: 450 Alloy Gear each, stock 20). Purple-quality random pool 50091 also holds them (chests).

## Solar Halo (7608: 4 Salted Butter, 3 Ferrous Chestnut, 3 Oasis Star)
| Item | Gather node (Cinder Ridge) | Commission pool (rule 3151) | Shop 123 |
|---|---|---|---|
| Salted Butter | none | 2000/30,500 = 6.6% for 2 units | 450 Alloy Gear |
| Ferrous Chestnut | rule 211, 30% of a pick, 1 unit | 6.6% for 2 units | 450 Alloy Gear |
| Oasis Star | rule 212 on the other node, 70% of a pick, 2 units | 6.6% for 2 units | 450 Alloy Gear |
The butter has **no gather node**: commissions or the shop only (or the purple pool). That is the bottleneck.

## Unknown
Which world object calls rules 170-212, how many exist and respawn; the commission count per day and which category you get; where Alloy Gear comes from. A decode of the entity component files would close the first.

## Update: node link decoded (from `data\entities\entities.db`, a sibling session's entity decode)
Gather nodes are entity stage type `TouchCook` (Chinese names, per-region skins of 3 tiers). Each public node class uses one rule; the rule's row for the map group you stand in decides the item.
| Tier | Rule | Pick | Daily cap (periodicity group, per day) | Nodes in Cinder Ridge (map 12) |
|---|---|---|---|---|
| A (staples: Potato, Prickle Pear in Verdantglade) | 210 | 70% x4 plain, 30% x2 better | 20 (group 13) | 50 |
| B (Ferrous Chestnut) | 211 | 70% x2 Chestnut, **30% x1 Ferrous Chestnut** | 10 (group 14) | 30 |
| C (Oasis Star) | 212 | **70% x2 Oasis Star**, 30% x1 Oasis Nova | 5 (group 15) | 18 |
- Node counts per map (A/B/C): Verdantglade 36/24/15, Cinder Ridge 50/30/18, Aqualis 50/28/20, Loong Haven 30/16/13, Aethyris 82/55/25, Harpadia 48/30/10, Ignis 44/30/10, Aeperis 45/23/10. Full node list: `data\entities\entities.db` table `placement`.
- Expected per day at the cap (assuming the cap counts harvests, shared across a tier; per class vs per group is unverified): 10 tier-B picks = 3.0 Ferrous Chestnut; 5 tier-C picks = 7.0 Oasis Star. So the 3 Ferrous Chestnut + 3 Oasis Star for Solar Halo take about one day of harvesting. Respawn time is not in the entity table (only the daily cap).
- **Salted Butter has no node** (no entity reward row). Only commissions (rule 3151, 7% per completion for 2 units), the purple cooking-ingredient chest pool (1 of 27) and shop 123 (450 Alloy Gear).
- **Alloy Gear source (table-verified drops, map group 12):** every monster kill in Cinder Ridge drops it: Minion 1, Elite 3, Boss 10, sacred beast 30, chest monsters 30/60/120 (iron/silver/gold). One Salted Butter from the shop = 450 Minion kills or 150 Elite kills.

### Effect on which commissions to take
- Chestnut and Oasis Star are covered by nodes (about 3 and 7 a day), so pool commissions are not needed for them.
- Butter: a pool commission (categories 5101, 5201, 5301, 5401, 5601) gives 0.07 x 2 = 0.14 butter on average, so 4 butter is about 29 such commissions. The shop alternative is 1,800 Alloy Gear (1,800 Minion kills). Yes, if you plan Solar Halo, prefer pool-carrying commission categories over the other 74 non-pool rows, in the region whose pool lists the ingredient you lack (pool 3151 for Cinder Ridge).
- Which category you are offered on a day is server-side (unknown).

## Update 2: harvest income, shop limits, recipe route (2026-12-20)
**Shop limits (table-verified):** Cinder Ridge shop levels 1-4 are shops 121-124 (level exp 0/3,500/8,000/13,000). The three butter grades sit in different levels: Butter (level 2, 150 Alloy Gear, stock 30), Salted Butter (level 3, 450, stock 20), Skimmed Butter (level 4, 1,350, stock 10). Same pattern for Curry, Thorn Pear, Chestnut (L2), Fragrant Curry, Ferrous Chestnut, Oasis Star (L3), Oasis Nova, Camel Milk (L4). The shops have no refresh cycle (RefreshCycleType None, goods "Default" = plain Inventory label, not the Daily/Weekly label), so the stock looks like a lifetime limit, not a restock. Not unlimited. No merge route between butter grades (not in TbItemMergeInfo).
**Harvest value if sold raw (Trading Post standard price per unit; floating band about 1/3x to 1.4x):** tier A items 5 (better version assumed 15), tier B 15 (better 45), tier C 45 (better 135). Expected at the daily cap, one region: A 20 x (0.7x4x5 + 0.3x2x15) = 460; B 10 x (0.7x2x15 + 0.3x1x45) = 345; C 5 x (0.7x2x45 + 0.3x1x135) = 517 => about 1,300 Dawnium a day before the 10-30% sale tax (assumed: better-version prices follow the tier pattern; cap is per tier group, shared; each listing 24 h, 8 shelves). If the cap is per node class instead, it multiplies by the number of classes per tier (unverified, user can test by harvesting after hitting the cap).
**Solar Halo (Orange, +1.5% speed per use):** ingredients 450 D at sticker, dish 600 D standard (user lists anywhere 200-1,800). Net at standard after 10% tax: dish 540 vs 405 selling the same ingredients raw, so cooking adds about 135 per dish (+33%) and is worth more the higher the listing sells. Bottleneck is butter (4 per dish, stock 20 = 5 dishes if shop stock never restocks).
**Buy recipes?** Recipes cost Luminium at auction (start 200 for 600-D dishes); the final bid is server-side. Break-even: recipe bid in Luminium (assume 1 Luminium = 1 Dawnium) / 135 per dish = 2 dishes at a 200 bid, 4-5 dishes at a 600 bid, before counting that Luminium has no known income source. Table-verified inputs; the bid and sell-through are server-side.

## Update 3: where to harvest, per map (table-verified from entity decode + TbMapAreaInfo)
Every map has 3 node tiers (A 20/day, B 10/day, C 5/day); the map decides which ingredients they give (plain 70%, better 30%; A gives 4/2, B and C give 2/1). Nodes spawn from area refresh groups (one of each tier per listed area), so the area count is the node count; intervals in the table are 300 s (A), 720 s (B), 3,600 s (C) after harvest, so the daily cap, not respawn, is the limit.
| Map (group) | Areas with nodes | Tier A | Tier B | Tier C |
|---|---|---|---|---|
| Verdantglade (11) | 71 | Potato / Sweet Potato | Rounberry / Plump Rounberry | Blue Bird Egg / Cobalt Bird Egg |
| Cinder Ridge (12) | 82 | Prickle Pear / Thorn Pear | Chestnut / Ferrous Chestnut | Oasis Star / Oasis Nova |
| Aqualis (13) | 92 | Aqua Dancer / Dancing Leaf | Petal Fish / Fresh Petal Fish | Octopus / Tidal Octopus |
| Loong Haven (14) | 99 | Beans / Crunchy Beans | Bamboo Shoot / Prime Bamboo Shoot | Giant Claws / Archclaw Crab |
| Aethyris (17) | 112 | Orchid Spore / Starlit Orchid Spore | Cloud Conch Fillets / Anemo Conch Fillets | Solberry / Golden Solberry |
| Harpadia (19) | 102 | Pumpkin / Giant Pumpkin | Bounceberry (both rows) | Crystal Pineapple / Sunlit Crystal Pineapple |
| Ignis (21) | 97 | Dragon Fruit / Succulent Dragon Fruit | Frozen Shrimp / Deep-Frozen Shrimp | Cryo Berry / Azure Cryo Berry |
| Aeperis (23) | 93 | Azurite Blueberry / Sweet Azurite Blueberry | Obsidian Sea Cucumber / Premium ... | Pink Diamond Fruit / Radiant ... |
Use `data\entities\entities.db` table `placement` (x,y per node) or `region_supply.csv` for exact spots; the region id of a node is not stored in `placement` (only the map).
**Daily value at the caps, sold at standard Trading Post price (prices now table-verified for every item):** 1,322 Dawnium per map per day (band minimum 460, maximum 1,905); Harpadia 1,742 (Bounceberry is listed twice, check). 10% tax at standard: about 1,190 net. Whether the cap is per map (per ingredient class) or shared across maps is unverified; if per class, harvesting in several maps multiplies income.
**Selling:** price offsets in the item rows: when at least 5 players and 10 behaviours (listings/requests, 120-minute window) touch an item the recommended price moves 5%, at 10 players and 20 behaviours 10% (server-side, direction not in tables). Selling fewer units per item per day is the lever; no table gives the price response per unit sold. The price you list is free within the band (about 0.33x to 1.44x standard). Fee: tax brackets (10% to 5,000, 20% to 20,000 ...) with unknown accumulation period; at about 1,300 a day you stay in the 10% bracket for up to 3 days if cumulative. The 5% privileged rate saves about 65 Dawnium a day at this income: weak reason alone to pay real money.

## Update 4: gather-node layer on the region map (2026-12-20)
`data\entities\world_map.html` (rebuild: `python scripts\entity_map_html.py data work\cfg data\entities\world_map.html`) now draws every ingredient node (TouchCook classes, rules 210/211/212) on maps 11, 12, 13, 14, 17, 19, 21, 23, with filters by tier, ingredient and "needed for recipe" (from `data\dish_values.csv`), a per-map legend, and hover (item split, cap, respawn). Node region ids come from the unlock cell grid (all nodes resolve). Node counts match Update 2/3 above. Table-verified per-harvest expectation (standard price per unit = StandardPrice / lot size): tier A 23, B 34.5, C 103.5 Dawnium; at the caps 460 + 345 + 517.5 = 1,322.5 per map, and it is the same on all 8 maps (every map's items have the same standard prices), so the 1,742 quoted for Harpadia above is not reproduced by the tables (Bounceberry 8224 = 15 each, 8225 = 45 each, like every other tier B). Still unknown: whether the daily cap is per map or shared.

## Update 5: farm planner on the region map (2026-12-21)
`world_map.html` has a "farm plan" box: pick recipes (several, or none = farm everything) and crafts; per tier it computes the harvests needed (expected value: a pick is 70% plain / 30% better, counts 4/2 for tier A and 2/1 for B and C), caps them at 20/10/5, and numbers the nodes nearest-next from a start (Shift-click sets it). Spare nodes (all other nodes of a needed tier) show as hollow rings; Alt-click a node marks it taken and the plan re-routes. Gather nodes give exactly 6 ingredients per map (3 tiers x plain/better); ingredients with no node (butter, meat, ...) are listed as "not a gather node on this map". Unknown: whether other players take public nodes, and whether the cap is per map or shared. Walking time is ignored by design.
