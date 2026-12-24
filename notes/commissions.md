# Commissions (Delegate orders): rewards, which to take, link to partner affinity

Built 2026-12-20 from `TbTaskInfo` (TaskType Delegate, 2,884 rows, 53 groups), `TbGameSettings.TaskSettings`, `TbRewardRuleInfo`, `TbConditionInfo`, `TbNpcInfo`, and client code (`DelegateTaskDetailDialog.cs`). Labels: **T** table-verified, **C** code-verified, **M** user-measured, **A** assumed/unverified, **S** server-side (not visible in tables).

## 1. Rules (T unless marked)
- Unlock: rank Apprentice III (T, game text "Reach Apprentice III to unlock Commissions"). You are past it.
- 4 new orders a day at 08:00, 12:00, 16:00, 20:00 (server time zone); you can hold **10**; at 10 new ones are not accepted, so skipping a day wastes orders (T text). Config: start count 4, refresh count 10, max 100 (`DelegateTaskInitCompleteCount`, `DelegateTaskRefreshCount`, `DelegateTaskMaxCount`).
- A **Quest Scroll** (item 117, Purple) adds one order (`DelegateTaskAddCountItemId`). A missed order can be retrieved for 40 Dawnium (shop_value.md section 17; **A**, not re-checked here).
- Each order has ONE goal: **deliver** a monster-drop item (e.g. Slime Gel) or **kill** 3 of a named monster; no timer (Duration 0). Whether delivered items are consumed is **A**.
- **Which order you are dealt is S** (the server rolls). The table gives the weights (`DelegateTaskRefreshWeights`, total 128,334): see section 2.

## 2. Order types by series (T weights, T rewards)
Group id = series (first two digits) + region (last digit 0-7). Regions 0-7 = Verdantglade, Cinder Ridge, Aqualis, Loong Haven, Aethyris, Harpadia, Ignis, Aeperis (T: group coin 11, 12, 13, 14, 18, 19, 21, 22 and the region's partner below).

| Series | Share of orders | Goal | Coin per order | Other rewards (mean per order, T) | Affinity to the region's partner |
|---|---|---|---|---|---|
| 51 | 59.1% | deliver | 150 kingdom coins | Rolla (nominal 1,500, rank-scaled), Raw Ore or Chrono Sand or Stone/Wood, 1-4 cooking ingredients | 120 |
| 52 | 29.6% | kill 3 | 150 | same kinds of low-tier goods | 120 |
| 53 | 1.6% | deliver | 300 | 1-2 tool packs (5 of Iron Hammer / Gold Pickaxe / Worn Knuckles / Sand Shovel), Stellatie, Destiny Fruit, Legendary skill shard | 240 |
| 54 | 1.4% | kill | 300 | same, tool pack, skill shard, Epic badge | 240 |
| 56 | 1.5% | kill | 300 | ingredients, skill shard | 240 |
| 57 | 3.9% | deliver / kill | none | a partner **Journal** (unlock item) | 0 |
| 58 | 1.5% | deliver / kill | none | a Special partner's Journal | 0 |
| 59 | 1.5% | kill (only group 5905) | none | Epic badge, Stellatie, Destiny Fruit, skill shard | 240 |

Weights in the settings include groups with no task rows (58 and 59 mostly); the tables below use only groups that have tasks (`commission_series.share_pct`: 51 60.5%, 52 30.3%, 53 1.6%, 54 1.4%, 56 1.5%, 57 4.0%, 58 0.5%, 59 0.2%); the table above shows the raw settings shares. Series 53, 54, 56, 57, 58, 59 are the "high value" groups (`DelegateTaskHighValueGroupIds`, T). Mean coin per order is about 150 (matches S029's 148). Series 57 and 58 give no coins and no affinity but the Journals that **meet** partners (see section 4).
Region split of the order weights (T, before the unlock gates below): Verdantglade, Cinder Ridge, Aqualis, Loong Haven 7.9% each; Aethyris 10.5%; Harpadia 14.1%; Ignis 18.8%; Aeperis 25.0%. Whether locked regions are skipped when rolling is S (A: yes, the group gates in section 3 exist for that).

## 3. Region gates (T; conditions 5400-5471, 6500-6571)
A region's orders need the region's partner(s) to be **friendship level 1 or higher** (Reina for Verdantglade with Akane, Karlos for Cinder Ridge, Eiichi for Aqualis, Hui for Loong Haven, Gerald for Aethyris, Lillie for Harpadia, Ymir for Ignis, Scarlett for Aeperis), or in series 57/58, **not yet met** (friendship below 1 and fewer than 3 Journals): these are the "meet this partner" orders. The 300-coin series also need the item, kill and story gates of that region (map reachability **A**). So with two maps open you mostly get Verdantglade and Cinder Ridge orders.

## 4. How commissions feed partner affinity (C + T)
- Each order carries `NpcFriendshipReward = {partner id: amount}`; the client reads exactly that entry for the publishing partner (C, `DelegateTaskDetailDialog.ShowNpcContent`). Amount: **120** (series 51/52), **240** (53/54/56/59), **0** (57/58). One partner per order.
- **CORRECTION (checked per task in the database):** every task names its own publishing partner, several per region. Verdantglade: Reina, Akane, Chief, Hermes, Carol, Qin, Killian, Molly, Mysterious Merchant; Cinder Ridge: Karlos, Micaela, Naira, Mateo, Braulio; Aqualis: Eiichi, Suzu, Juubee, Mio, Mayoi; Loong Haven: Hui, Ming, Suimo, Wuji, Jiangwang; later regions in table `commission_regions`. Per partner chance: table `commission_partners` (T counts, A equal chance per task in a group). Which order you get is S.
- Expected affinity: 0.887 x 120 + 0.059 x 240 = about **121 per order, about 480 per day** if you take all 4 (T weights), spread over the regions you have unlocked.
- Scale (T, `scripts\affinity.py`): level 2 needs 300, level 20 needs 10,600, level 30 19,750 (curves differ by partner kind). 480 a day is **one gift's worth of affinity per order**: a 30 Dawnium Vault gift is 160 affinity, so one order is about 18 Dawnium of affinity (derived, A on the Dawnium value; the 6.7 affinity per Dawnium rate is from shop_value.md section 21).
- Your partners (M, Companion screen 2026-12-16): Killian 20, Hermes 20, Qin 20, Akane 17, Karlos 2, Chief 1. Orders go to whoever publishes them, so the low-level ones (Karlos, Chief, and unmet partners) gain relatively most per level; the order's partner is shown on the order (C), so for affinity targets choose orders by partner. **Correction: Killian, Hermes, Qin and Akane DO publish Verdantglade orders** (about 0.23-0.28 orders a day each when only maps 11 and 12 are open; `commission_partner_daily`). Karlos, Micaela, Naira, Mateo and Braulio share Cinder Ridge. Reina publishes only about 0.14 a day.
- Stat value of those levels is small until level 10+ (Karlos level 12: 92 ATK / 444 HP). Do not take orders for the stats; take them for coins and drops.

## 5. Which to take (decision list)
1. **Always take series 53, 54, 56, 59 and any 57/58 order** (300 coins or Stellatie, tool packs, skill shards, or a Journal that opens a partner). Rare, so no cost reasoning needed.
2. **Series 51 / 52: take while the goods are on hand.** 150 coins is a Stellatie every 4 orders at par-ish (10 coins = 1 Dawnium sticker). Deliver orders cost only drops you collect anyway; kill orders cost 3 kills.
3. **Never sit at 10 held.** New orders then fall away; they are worth about 148 coins each. A missed-order retrieval is 40 Dawnium: only for 53/54 type orders.
4. Keep Quest Scrolls for when you have free orders slots and map time (Vault price about 96 D, value about 135 D, A estimate).
5. If both Verdantglade and Cinder Ridge are open, aim the kills/deliveries at whichever kingdom's shop level you are about to unlock (shop levels at 3,500 / 8,000 / 13,000 coins; see region_shop_strategy.md).

## 6. Not the same system
`TbArrestMonsterInfo` (148 rows) are **arrest/wanted boss fights**, not the commission board: they pay 100-500 Rolla and Affection Tokens (social friend currency), not partner affinity (T). FW002 in facts.md calls them commissions; that label is loose (U). Partner **adventures** (`TbNpcAdventureTravelInfo`, 1,728 rows) are a separate partner-travel system paying Stellatie and Covenite; not analysed here.

## 7. Unknown / server-side
Which order and which partner you are dealt; whether locked-region groups are excluded when rolling; actual Rolla (rank scaling via `SubRankCountId`); whether the 4-a-day schedule follows your server time zone; whether there is a weekly cap on Journal orders.

## 8. Queryable tables (built by `scripts\strategy_tables.py`, called from `build_db.py`)
`commission_groups` (53 groups), `commission_series`, `commission_regions`, `commission_partners` (chance per partner), plus **input** tables `player_state` (kingdom, is_open, coins_spent, coins_held, orders_per_day) and `commission_targets` (kingdom, kind coins/affinity, amount), and views `commission_daily`, `commission_partner_daily`, `commission_target_days`, `shop_level_now`, `shop_next_buys`. Copies of `kingdom_offers`, `kingdom_shops`, `kingdom_coins` from the shop wiki. Edit the input tables, then `python scripts\strategy_tables.py --save-state` to keep them across rebuilds. Example: `python scripts\q.py sql "select * from commission_target_days"`. The engine can use series shares and per-order means as the order distribution; you cannot choose an order, but you can compare expected days to a target (coins: about 44 days to shop level 4 with maps 11 and 12 open, A).
