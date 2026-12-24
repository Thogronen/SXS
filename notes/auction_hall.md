# Auction House and Trading Post - map of every section (revised 2026-12-20)

Tags: **T** table-verified, **I** inference from tables, **A** assumed, **U** server-side/unknown, **M** user-measured. Yardstick 1 stamina = 4.8 Dawnium (A, `shop_value.md`).
Sections: **Auction House** (`TbAuctionGoodsInfo`, player bids) and **Trading Post** (`TbTradingPostItemInfo`, standing price market). Correction to my first version: Dawnium **can buy** things here (Trading Post: ingredients and shards); and Trading Post prices are **per unit at about sticker**, not 3x as I wrote (see 2).

## 1. Currencies (T)
- Dawnium (item 2) is what every **seller** receives (`SellerMoney` 2, `SellMoneyId` 2 on all 313 rows).
- Luminium (item 15, paid gifts and battle pass only, FW002) is what **buyers** pay in the Auction (`BuyerMoney` 15) and for two Trading Post sections (dishes, appearance boxes). The other four Trading Post sections are Dawnium both ways.
- **No row anywhere pays a player Luminium for a sale** (T). Whether the auction price a buyer pays is converted 1:1 into the seller's Dawnium is **U**.
- **What Luminium buys (T):** only these: the 657 auction gear pieces and 63 recipes (as bids), the 32 Trading Post dishes and 69 appearance gift boxes. No `TbShopGoodsInfo` row is priced in currency 15 (checked: 0 rows); the ledger shows one other reference (a match-3 mini-game row). So Luminium is not a shop currency in the tables.
- Fees on Dawnium income (`TbTradeTaxRateInfo`, T): Auction 10% up to 5,000, 20% to 20,000, 30% above (5/12/20 with the privilege item 330). Trading Post: 10/20/30/50/70% at 5,000 / 20,000 / 100,000 / 200,000 (5/12/20/40/60 privileged). Whether brackets are marginal or flat is U.

## 2. Trading Post sections (T unless noted)
All rows: 10% daily price drift inside a min-max band; 8 shelves (+16 unlockable); 24 h listing; selling price shown over 7 days; steering by GM NPCs exists (U effect). `StandardPrice` is **per lot of `TradeFixedCount` items**: dividing by the lot size gives exactly the sticker price for ingredients, dishes, gems and pet food (ratio 1.00), 6.06x sticker for shards, 0.30x for gift boxes (T arithmetic). So the lot reading is right and my first note's "ingredient 45 each = 3x sticker" was wrong.

| Section | Rows | You pay | You get | Lot | Std price per lot | Band per lot | Max per listing | Value per unit |
|---|---|---|---|---|---|---|---|---|
| Cooking material | 81 | Dawnium | Dawnium | 1-5 | 45 (Exquisite Meat 135, 8003 only) | 15-65 (45-200) | 999 | sticker 15 D (3.1 S); sells at sticker minus 10% tax: **no profit trading raw**, only a way to get a missing ingredient at sticker |
| Cooked dishes | 32 | Luminium | Dawnium | 1 | 600 / 1,800 / 3,600 | 200-10,800 | 99 | dish = sticker; ingredients cost about 75% of that at sticker (below) |
| Gear shards | 74 | Dawnium | Dawnium | 10 | 100-1,200 (most 250 or 400) | 10-1,500 | 100 | 25-40 D per shard (most), vs sticker 6 D: **the only section priced above sticker** |
| Appearance gift boxes | 69 | Luminium | Dawnium | 1 | 300 | 100-1,000 | 1 | sell 270 D net per box; sticker 1,000 |
| Gems (T1...) | 48 | Dawnium | Dawnium | 1 | 50-3,600 | 25-10,800 | 99 | flagged `IsObsolete` (T): treat as not tradable |
| Pet ability food | 9 | Dawnium | Dawnium | 3 | 30-160 | 15-320 | 999 | flagged obsolete |
- Gate: all but pet food carry a rank gate (`RankLimit` 1). Shards use "=" (73 rows): only the shard whose set matches the player's tier can be traded (I); `DaysLimit` 0-83 is a day gate whose meaning is U.
- **You cannot buy** ore, Rolla, sand, Rare Chrono Sand, Stellatie, Covenite, stamina, badges or any upgrade material here (T); the only upgrade-relevant thing is the shard line.

## 3. Auction House sections (T unless noted)
- 720 goods: **657 gear pieces, start price 100** (73 sets x 9 slots: Sword, Wand, Book, Ball, Shield, Helmet, Clothes, Glove, Boot) and 63 recipes (100-1,200). All 657 gear ids are exactly the merge-result pieces of the 73 shard sets (`TbEquipPieceMergeInfo`, T), so every auction piece is something 100 shards can make.
- Bids: +10 to 1,000, +50 to 2,000, +100 to 5,000, +200 to 10,000, +500 above (`TbAuctionGoodsPriceIncreaseInfo`); max price 999,999; listing duration **5 hours flat, does NOT refresh on bids** (user-corrected 2026-12-21; table `AuctionSetting` lists 6 h with `AuctionDurationResetIntervalMinutes` 5 — check auctions every 5 hours); 4 (+4) booths; 30 min protection; listings 30 days; outbid money returned.
- Buyer pays Luminium (T), so a player with only Dawnium **cannot buy** at the Auction (I); they can only list.

## 4. What the player needs vs this system
Needs (from `stamina_budget.md`, `shop_value.md`, flow web; A): Raw Ore, Rolla, Chrono Sand, Rare Chrono Sand, Stellatie, Covenite, skill shards, relic items, stamina. **None is sold here** (T). The system's real upside is the gear-shard line (a free daily-dungeon drop) and the Dawnium it converts to.

## 5. Routes to value (Dawnium and Luminium)
Shard facts (T): dungeon rewards pay 3-12 shards per run (`TbDailyDungeonMapGroupInfo`, 707 reward rows, e.g. Sakura Shard 6-10), gear recycling pays 20 shards per piece (`TbItemInfo` RecycleReward), 100 shards merge into one piece of a chosen slot of that set (Divine for the older sets, Mythic for the newer: the string says so), merge table `TbEquipPieceMergeInfo` 73 rows all 100.

| Route | Table-verified | Needs server data | Expected value |
|---|---|---|---|
| R1 Sell your shard drops | std 250 or 400 per lot of 10, band 10-1,500, max 100 a listing, 10% tax up to 5,000 | demand, GM steering, whether the price floats to the band bottom (10 per lot) | 25-40 D per shard x 0.9 = 22-36 D (4.7-7.5 S); one dungeon run of 6-10 shards = 135-360 D (28-75 S) **if sold at standard**; at the band floor 1 D per shard |
| R2 Buy 100 shards, merge, keep | cost 2,500-4,000 D (250-400 per lot x 10) for most sets, up to 12,000 D for 1,200-per-lot sets | gear value of a Divine/Mythic piece for the class | 520-830 S per piece at the yardstick; compare with the free route (6-10 drops a run: 10-17 runs per piece) |
| R3 Buy 100 shards, merge, sell at auction | tax, bid steps, 100 start | final bid, buyer's Luminium-to-Dawnium conversion | Break-even bid = cost / (1 - tax): about 2,800-4,400 D (10%) for 250-400 shards; **P(bid >= that) is U**. The 100 start price is a floor, not a market price (I: shards are 6x sticker, so a finished piece should clear several thousand, but no table says) |
| R4 Cook and sell dishes | recipes, ingredient lists, std dish 600 / 1,800 / 3,600, ingredient cost at sticker about 75-77% of dish price (450 of 600; 1,350 of 1,800; 2,700 of 3,600) | recipe unlocks, cooking time/stamina, dish demand (Luminium buyers) | 25% gross on bought ingredients, minus 10% tax = **+90 D per 600-D dish if the ingredients are bought**, +540 if gathered free (gathering cost is U) |
| R5 Sell gift boxes | std 300, 10% tax, 1 per listing, boxes drop at 1-5% from specific rules | Dawnium side price volatility | 270 D net (56 S) per box you do not need |
| R6 Luminium from Dawnium | none | - | **No route exists in the tables** (sell side is Dawnium only). Only a server-side conversion would create one |

Rough sizes (A): the free daily Dawnium is 170 a day (`dawnium_income.md`); one run of shard sales at standard (135-360 D) is worth more than that if you run several dungeons a day. This **depends entirely on whether the sale price is per lot at standard (T) and whether anyone buys at standard (U)**. First thing to read in game: the actual listed price of one lot of your current set's shards, and how fast it sells.

## 6. Buy / sell / skip
- **Sell:** surplus shards only after you know what the next piece of the set is worth to you (100 shards = one piece of choice; a piece is worth more than 3,000 D of sticker-ish shard sales only if you will wear it). Dishes you cannot use and boxes you do not need.
- **Buy (Dawnium):** a missing cooking ingredient at sticker; shards only if you are short of a set piece and the free drops are too slow (R2).
- **Skip:** gems and pet food (obsolete flag), listing raw ingredients (sticker minus tax is a loss versus keeping them for recipes), auction bidding (needs Luminium), any attempt to farm Luminium.

## 7. Unknown (server side)
Actual prices and demand; whether auction proceeds are converted from Luminium; marginal vs flat tax brackets; GM steering effect; the meaning of `DaysLimit` and the "=" rank gate; auction piece quality; dungeon entry costs and daily caps (so the real shard income per day); whether the auction lists Mythic or Divine versions.

Data: `TbAuctionGoodsInfo`, `TbAuctionGoodsPriceIncreaseInfo`, `TbTradingPostItemInfo`, `TbTradingPostItemInterveneLevelInfo` (steering offsets 0-3,200), `TbTradeTaxRateInfo`, `TbEquipPieceMergeInfo`, `TbGameSettings` (AuctionSetting, TradingPostSetting).

## 8. Price mechanics and the recipe route (added 2026-12-20, answers "what is a standard price")
**Standard price** = `StandardPrice`, the reference price of one lot (T). Two kinds of rows, by `IsFixedPrice` (T):
- **Fixed band (1): dishes (32) and appearance gift boxes (69).** CORRECTED (user-measured): the band does not drift, but the seller lists anywhere inside it (Curry Feast 200-1,800, standard 600). 600 / 1,800 / 3,600 for dishes and 300 for a box are only the reference price (see section 10).
- **Floating (0): ingredients (81), gear shards (74), gems (48), pet food (9).** Price drifts up to 10% a day (`DailyFluctuation`) inside the band (ingredient 15-65 for 45; shard 10-1,500 for 250-1,200), nudged by player and behaviour offsets (5/10/5%, 10/20/10%, 50/100/20% in `PriceOffset1-3` for shards and ingredients) and, for 60 ingredients rows, by GM steering (`GmInterveneCount` 60; shards 0). So for ingredients and shards the real price is an unknown point in the band: **value = standard price only as a mean (I); the band is the hard limit (T)**.

**Buy in Luminium, sell for Dawnium (dishes, boxes).** The table has one price number per item and two currency ids (buyer 15, seller 2). **I:** a fixed price P means the buyer pays P Luminium and the seller receives P Dawnium minus tax. This matches what you see in game (sell side shows Dawnium, buy side Luminium); the listed price is the seller's choice inside the band. Not table-verified: the conversion is server code. Consequence: **you never get Luminium back from a sale**, and Dawnium cannot buy dishes or boxes. Dawnium buys only floating items (ingredients, shards).

**Recipe route (auction recipe, cook, sell dish for Dawnium).** Recipe start prices: 100 (31 low-tier recipes whose dishes are not traded), 200 (16 recipes -> 600-D dishes), 600 (8 -> 1,800 dishes), 1,200 (8 -> 3,600 dishes). The currency of the bid is Luminium (T, `BuyerMoney`), the final price is a bid above the start (U). Per dish, net of the 10% tax bracket (T):

| Dish std | Net per dish | Ingredients at sticker (T, from `TbCookingInfo` x `TbItemInfo.Price`) | Margin if ingredients bought | Margin if gathered |
|---|---|---|---|---|
| 600 | 540 | 450-540 | 0 to +90 | +540 |
| 1,800 | 1,620 | 1,350-1,620 | 0 to +270 | +1,620 |
| 3,600 | 3,240 | 2,700-2,835 | +405 to +540 | +3,240 |

So the recipe's start price is recovered by one dish in Dawnium terms (200 vs 540, 600 vs 1,620, 1,200 vs 3,240), **but only if the ingredients are gathered or otherwise free**; bought at sticker the route earns about 0-15%. Income per week is capped by what you can gather, the 8 shelves (+16), 24 h listings, max 99 a listing, tax brackets (10% to 5,000 income, 20% to 20,000, 30% above; per-period meaning U) and demand (U). Rank gate on all dishes (T). Compare the existing finding that dishes are worth about their ingredients (`recipes.md` section 3): the route converts **gathered ingredients into Dawnium at about 90%** of the dish price, instead of ingredients' own sticker; that is the whole gain.
Luminium spent on a recipe is gone and has no table value; if you have no free Luminium the recipe route is closed (I).

## 9. Source of each number (audit)
Read straight from tables: all prices, bands, lots, fixed flags, currencies, offsets, recipe/dish pairing (by "Recipe: <dish>" name), ingredient sums. Computed by me: net after tax, margins, ratios. Inferred: the 1:1 Luminium to Dawnium reading, floating-price mean, bracket marginality. Not in tables: real bids, demand, GM effect.

## 10. Correction (2026-12-20, from the player): dishes are NOT fixed
In game a dish can be listed anywhere in its band (Curry Feast 200 to 1,800; standard 600). So `IsFixedPrice=1` only means the **band is fixed** (no auto drift, T flag; meaning I) and the seller sets the price inside [Min, Max] = [1/3, 3x] standard (T for dishes; ingredients 0.33x-1.44x of 45, shards 0.04x-1.25x of 400 or 0.04-1.25 per lot). Sections 2 and 8 above read "fixed" wrongly; the table numbers stand, the interpretation changes: **the price you get is your listing price, limited by what buyers will pay (U)**.
- Net Dawnium per dish = price x 0.9 (first 5,000 income). Range for Curry Feast: 180 (at 200) to 1,620 (at 1,800).
- Ingredients: Curry Feast needs Prime Meat x2, Fragrant Curry x4, Ferrous Chestnut x3, Oasis Star x3 = 12 units, sticker 45 each (T). Sold raw they list between 15 and 65 each: 180 to 780 for the set. **Dish at the minimum (200) is about the same as selling the 12 ingredients raw at their minimum (180): cooking adds about 11%, not worth the effort. Above about 450 per dish (the ingredient set at standard) cooking wins; the dish band goes to 3x, the ingredient band only to 1.44x**, so the dish is the product that can capture a high price and the raw ingredient cannot.
- Where the ingredients come from (T, `item_flows`): Fragrant Curry, Ferrous Chestnut and Oasis Star: 148 task rows each (2 units a row; the commission/task tables), a shop row, random reward pools; Prime Meat: 4 monster drops, a merge chain from lower meats, one reward rule. Source details per region: `notes\recipes.md` (sibling session).
- Test to run (no personal numbers needed by the engine): the engine can value a dish route as `net = 0.9 x list_price - ingredient_opportunity`, with `list_price` an input per dish and `ingredient_opportunity` = 0 when gathered as a by-product (A).
