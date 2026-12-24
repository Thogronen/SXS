# Recipes, cooking and merges (table analysis, 2026-12-20)

Sources: TbCookingInfo (110 rows), TbItemMergeInfo (38 rows), TbCookingPropEffectFullInfo, TbEntityProp (dish stat bundles = entity 20000 + dish id), TbItemInfo.Price, item_flows. All table-verified unless marked. "Value" = TbItemInfo.Price in Dawnium (shop/recycle value, not a market price).

## 1. What recipe-like tables exist
| Table | Rows | What it does |
|---|---|---|
| TbCookingInfo | 110 | Dishes: 8 Recovery (heal) dishes, 102 Buff dishes. Inputs in Materials (JSON id: count) |
| TbItemMergeInfo | 38 | Tier-up merges, one input kind only (see section 4) |
| TbCookingPropEffectFullInfo | 284 | Diminishing returns per dish by number of uses |
| TbIceCreamFormulaInfo (20), TbActivityMiniGameBBQFormulaInfo (72) | | Event minigame score formulas (score only, no item output) |
| TbRandomTreasureExchangeInfo | 6 | Exchange of chest/shard items for reward rules, not a crafting recipe |
| TbEquipPieceMergeInfo | | Gear piece merge (see facts S014), not re-analysed here |
There is no gear forging, potion or material-synthesis table beyond these. Cooking is the only multi-input recipe system.

## 2. Cooking: structure
- 96 formula items (CookingFormula, ids 7022-7411) unlock buff dishes; 8 Recovery dishes and a few starter buff dishes (7520, 7521, 7525-7527, 7550) need no formula.
- 98 CookingMaterial items (8000-8268). 87 are sold in some shop; 11 are not shop-sold: Raw Meat, Tender Meat, Prime Meat, Exquisite Meat, Green Grains, Mushroom, Mustard Greens, Amber Resin, Corn, Shimmering Vanilla, Crystal Apple (meats come from monster drops, chests and the meat merge chain; the others from map pickups).
- Dishes come in blocks of 12 per region: 7550-7561, 7600-7611, 7650-7661, 7700-7711, 7750-7761, 7800-7811, 7850-7861, 7900-7911. Within a block: 3 White (value 60), 4 Blue/Purple (180), 2 Orange (600) x2, 1 gold-ish (1800) and 1 top (3600). The top two need recipes bought for 2,400 and 4,800 Dawnium; the 600/800-currency recipes at region shops cost 600 of the region currency or 800 Dawnium.
- Region currencies for recipe/ingredient shops: 11 Abundance Leaf (block 7550), 12 Alloy Gear (7600), 13 Shimmer Scale (7650), 14 Blade Coin (7700), 18 Aethyrine Crest (7750), 19 Points (7800), 21 Frostflame Coin (7850), 22 (7900). Region ingredients cost e.g. 50 (White) / 150 (Blue) / 450 (Purple) / 1,350 (Orange) in that currency, or 1/10 of that in Dawnium for some Orange (Cobalt Bird Egg 135 Dawnium). So ingredient price is exactly 10x the Dawnium value in region currency (table-verified).
- Buff dishes give a stat bundle (TbEntityProp 27xxx): e.g. Honeyed Roast AttackScale 2000, Fruit-Glazed Stew CritPower 2000, Dance of Transcendence CureAdd 4000, Moonlight Delight MaxHp 4000 + CookFinalDmgReduce 4000, Golden Dumplings Attack 4000 + CookFinalDmgAdd 4000. The scale unit (10000 = 100%?) is not decoded; per-use size is in facts FM006 (+1% Purple, +1.5% Orange, +3-7% Gold per use). In-game measure so far: dish total ATK 20 / DEF 18 (B045).
- Diminishing returns (TbCookingPropEffectFullInfo, same for all rows checked): use 1-10 = 100%, 11-30 = 50%, 31-50 = 20%, 51+ = 5%, counted per dish.
- Recovery dishes: 8 dishes (7500-7507), make 50 per craft (Count 50) for 2 Water-type base + 4 grain-type; heal 8% + flat (1,000 / 5,000 / 15,000 / 45,000 / 135,000 / 400,000 / 1.2M / 3.6M by region map class 12..23).

## 3. Value of dishes versus ingredients (Dawnium value, Mage-relevant blocks)
Output value is by design about equal to input value (rules: White 60 vs 50-65; Blue/Purple 180 vs 150-180; 600 vs 450-540; 1800 vs 1350-1485; 3600 vs 2700-2835). So cooking never creates currency value; the point is the stat bundle. Examples (ingredient value / dish value):
- Block 7600 (Alloy Gear, my best guess for a Mage at level 44-45, see assumptions): Fruit-Glazed Stew 180/180 CritPower 2000; Tagine Pot Stew 180/180; Roast Meat with Chestnuts 180/180 (also 2,000 Rolla of pepper); Toasted Sweet Nut 150/180 Block 2000; Solar Halo 450/600 CureAdd 3000; Curry Feast 540/600 Speed 3000; Dance of Transcendence 1,620/1,800 CureAdd 4000; Moonlight Delight 2,700/3,600 MaxHp 4000 + CookFinalDmgReduce 4000.
- Block 7550: Honeyed Roast 180/180 Attack 2000; Royal Meat Pizza 1,485/1,800 CookFinalDmgAdd 4000; Truffle Cake 2,835/3,600 CritRate 4000 + CritPower 6000.
- Block 7650: Classic Takoyaki 450/600 CritRate 3000; Ocean Gem Sashimi 1,350/1,800 CritRate 4000.
- Block 7700: Braised Meatballs 180/180 Attack 2000; Surf & Turf Hotpot 1,485/1,800 CookFinalDmgReduce 4000; Golden Dumplings 2,835/3,600 Attack 4000 + CookFinalDmgAdd 4000.

## 4. Merges (TbItemMergeInfo, all single-input tier-ups)
| Chain | Ratio | Value check |
|---|---|---|
| Chrono Sand to Rare Chrono Sand to Epic Chrono Sand | 5:1 each | Chrono Sand value 12 Rolla |
| Fresh Essence, Focus Essence, Inspiration Essence (pet aptitude food) | 4:1 | |
| Magic Wool, Bronze Wool, Silver Wool; Brown Egg, Bronze Egg, Silver Egg | 4:1 | |
| Raw, Tender, Prime, Exquisite Meat | 3:1 | values 5, 15, 45, 135 Dawnium: exactly x3, no loss |
| 12 monster-drop pairs (43000-43070, e.g. Slime Oil to Slime Gel) | 3:1 | |
| Rare/Epic/Legendary/Mythic Universal Relic Shard | 6:1 | |
Merges are value-neutral (meat) or a pure convenience/sink; nothing here beats buying the output directly where a shop sells it. Chrono Sand and the monster-drop pairs have no cheaper alternative route in tables.

## 5. Judgement for a Mage at level 44-45
- Buy/farm ingredients at the cheap region-currency price (Dawnium-valued items cost the same as buying elsewhere); never pay Dawnium for the Orange/Gold recipes (2,400-4,800 Dawnium) unless the effect is critical: they cost the same value as the ingredients again and add only a small stat.
- Best value tier for a Mage is the Purple dishes (180 value): Honeyed Roast (Attack), Fruit-Glazed Stew (CritPower) are cheapest per stat; Mage needs damage so Attack/CritPower/CookFinalDmgAdd matter (Defence, Block, CureAdd matter less; Herbote heal scales with own stats so CureAdd may matter, unverified).
- Because of diminishing returns (full only for the first 10 uses per dish), spread across many different dishes: ten different cheap dishes beat repeating one. Cheap White dishes (value 60) give only 1000-scale bundles, worth doing for the first 10 uses each.
- Recovery dishes are heal items; the current-region one is worth stocking (cheap: Water + a grain, 50 per craft); they are not a stat source.
- Assumed (unverified): the block-to-region mapping (blocks 7550/7600/7650/7700... follow currencies 11/12/13/14...; Cinder Ridge at level 44-46 matching block 7600 is a guess from notes/day1_plan.md). Buff duration is 0 in TbStatusEffectInfo (the dish buff is permanent stat via the per-use mechanism in FM006); whether the stat is permanent or timed in game is code-derived, not user-measured.

## 6. How big are dishes really? (added 2026-12-20, from client code + level_props)
Mechanism (table + code verified): a Prop dish adds `BaseXPercent` per use from `level_props` class = dish id, level = the dish item's Rank (CalcCookingPropValue). Per use at full efficiency: Purple (Rank 3) +1.0% of base, Orange (Rank 4) +1.5%, Gold (Rank 5) +3% or +7% (top dish of each block). Efficiency 100% for uses 1-10, 50% for 11-30, 20% for 31-50, 5% after, per dish. Four stats only: Attack, Defence, Max HP, Speed. 66 dishes carry a Prop (15 Attack, 19 Defence, 15 Speed, 17 Max HP). The separate fight-time buff in the dish table (e.g. Crit Power 2000) has no duration or size we could decode, so it is not valued.
- "Base" assumed = the character-sheet base value (user-measured B045: Attack 1,750, Defence 1,750, HP 8,770, Speed 1,400). One Purple use is then +17.5 Attack = 0.26% of the total 6,750; ten uses of one dish +175 = 2.6%. That fits the measured dish line of 20 ATK / 18 DEF (about one use). Unverified in game.
- Cost per +1% of base (ingredient value in Dawnium, uses 1-10): Purple 150-180, Orange 300-360, Gold 386-540. Uses 11-30 cost double that per point, 31-50 five times, past 50 twenty times.
- Attack, cheapest first (10 uses each): 7 Purple dishes give +70% of base for 12,300 value (= +1,225 Attack, +18% of total); 4 Orange add +60% for 18,000 more; 4 Gold add +200% for 83,700 more. All 15 dishes x 10 uses: +330% of base for 114,000 value. Same shape for Defence, Speed, Max HP (+350-375% for about 120,000).
- Where to stop caring: the first 10 uses of every Purple dish are cheap (150-180 per +1% = about +0.26% of total Attack each) and are the right target; from the second tier of efficiency (uses 11-30) a use costs as much as an Orange dish's first uses. Gold dishes at 386-540 per +1% are only worth it once cheaper options are used up or income is large. Practical rule: do all cheap Purple dishes 10 times, then Orange, then decide on Gold; never go past 10 uses on one dish while another dish of the same stat still has unused first uses.
- Verdict: dishes are not tiny. A full Purple set is +70% base Attack (about +18% of total) for roughly 12,300 value, comparable to a gear upgrade, but the gain comes one use at a time (each use = one crafted dish). Whether you can afford it depends on income in region currency (value is 10x in Alloy Gear, etc.), not tables.

## 7. Merge value loss (table: TbItemInfo.Price, input x count vs output)
- Value-neutral: Chrono Sand (5 x 12 Rolla = 60), wool, egg, essence (4 x 10 = 40 Dawnium), meats (3 x 5 = 15), and the 12 monster-drop pairs (3 x 5 = 15).
- Lossy: Universal Relic Shards: 6 x 5 = 30 in, 10 out (Epic), 60 in / 20 out (Legendary), 120 in / 40 out (Mythic): you lose two thirds of the price value. Whether that matters depends on what a shard is worth in use, not in Price (relic shards are not priced on a market). Treat Price as a floor.
- The engine tables: data\dish_values.csv (66 rows: dish, stat, % per use, ingredient value, % after 10/30/50 uses, value per +1%, ingredients) and data\merge_values.csv (38 rows with per-unit Price and totals). Rebuild: `python scripts\cook_values.py`.

## 8. Eat or sell? (added 2026-12-20; trading data from notes\auction_hall.md, TbTradingPostItemInfo)
- Only 32 dishes can be sold at all: 16 Orange and 16 Gold ones (Trading Post, section "Cooked dishes"). Purple and White dishes cannot be listed (table-verified). The Auction House sells only gear pieces and 63 recipes, no dishes.
- Sale: standard price 600 (Orange) / 1,800 / 3,600 (Gold) Dawnium per dish, band 200-10,800, 10% daily drift, 99 per listing, tax 10% on Dawnium income up to 5,000 (20% to 20,000, 30% above; marginal or flat is unknown). Buyers pay Luminium, a paid-only currency, so demand is thin or unknown (unverified).
- Profit per dish at standard price if you BUY every ingredient at sticker: Orange 600 x 0.9 - 450 = +90; 1,800-dish 1,620 - 1,350 = +270; 3,600-dish 3,240 - 2,700 = +540. Ingredients gathered for free: +540 / +1,620 / +3,240.
- Recipe payback: Orange recipe 800 Dawnium (or 600 region currency in some blocks) / 90 = 9 dishes; 2,400 recipe / 270 = 9; 4,800 / 540 = 9. Recipes also drop free from commission/task reward pools (rules 3100/3101 at 12-19% per pool pick), which removes the cost.
- Versus eating: one Orange dish eaten gives +1.5% of base for 450 value (300 per +1%); sold it nets +90. Eating wins until a stat's first-10-uses are all done; selling only makes sense for surplus dishes (stat uses already past 10 on every dish) or if ingredients are free. 90 Dawnium a dish is small next to 170 Dawnium daily free income (notes\dawnium_income.md), and the Luminium buyer side is unverified.
- The extra cog (ingredients): 87 of 98 ingredients are shop-sold (in the Trading Post at sticker, minus the same 10% tax when you sell, so buying is at sticker) and 11 are not (meats, grains, mushrooms, mustard greens, amber resin, corn, vanilla, apple): those come from monsters, chests and map pickups. Gathering time/stamina is not in tables.
- Verdict: for a Mage at 44-45, cook to eat, not to sell. Sell only Orange/Gold surplus.

## 9. Where every recipe comes from (added 2026-12-20; TbShopGoodsInfo via TbShopGoodsGroupInfo / TbShopInfo, TbTaskInfo, item_flows)
96 CookingFormula items:
| Source | Recipes | Detail |
|---|---|---|
| Region shops 111-164 (Type Normal), 600 of the region currency | 32 | Blue/lower-tier recipes, 2 per shop, one shop pair per region (Abundance Leaf, Alloy Gear, Shimmer Scale, Blade Coin, Aethyrine Crest, Points, Frostflame Coin, 星珀币), purchase unlimited |
| Shop 58 (Map type, trader 8416), Dawnium | 30 | All Orange (800) and Gold (2,400 / 4,800) recipes of 8 regions except two |
| Orphans: Frostflame Dance, Frostflame Fusion | 2 | Priced 2,400 / 4,800 Dawnium in TbShopGoodsInfo but in no goods group, so no shop lists them (unverified why) |
| Event shops 509, 510 (Wonder Ticket) | 2 | Wonder Hotpot, Skyreach Jelly |
| Commission only (Delegate tasks, reward rules 3100-3107, 12-25% per pick) | 31 | Every Purple recipe (4 per region, the cheap +1% dishes), plus Honeyed Roast etc. |
| Fixed reward 90 | 1 | Wonder Skewers (Purple) |
| Both shop and commission | 16 | The Orange recipes also sit in the commission pools at 12% pick |
Commission pools: TbTaskInfo Delegate groups 5600 (27 tasks), 5601 (15), 5602 (17) carry rules 3100-3107, one rule per region. So the user's belief holds for the Purple tier, the one that matters for cheap stats: those are commission-only. Orange/Gold can be bought for Dawnium (table-verified, not seen in game).

## 10. Orange and Gold recipes: how to get them, and the odds (table-verified, not seen in game)
Machine-readable: `data\recipe_sources.csv` (one row per recipe: shop price, map gate, commission group, rule, odds per commission). Built by `scripts\recipe_sources.py`.

| Tier | Count | Shop 58 (Dawnium) | Commissions | Notes |
|---|---|---|---|---|
| Orange | 16 (2 per region) | 800 each | 12.5% per commission in that region's group (each region's reward rule has total weight 1,600; Orange weight 200 each) | Event Orange Wonder Hotpot is a Wonder Ticket event good only |
| Gold | 16 (2 per region) | 2,400 (first dish per region) or 4,800 (second) | **none** | Shop only. No commission, drop or reward row anywhere |
| Purple (for comparison) | 31 | not sold | 18.75% (25% in the 3-recipe Ramen region) each | commission-only |

- **Shop gate.** Every regional Orange/Gold shop good carries a MapClassId condition (12, 13, 14, 17, 19, 21, 23) except Royal Meat Pizza and Truffle Cake, which have none. So the recipe is buyable only once that map is reached (condition meaning is assumed, from the field name).
- **Commissions.** The eight Delegate groups (5600-5607) hold 15-35 tasks each, all Daily refresh and repeatable. Every completion rolls reward rule 310x at 100% to give exactly one of that region's 5-6 recipes (assumed that a roll always happens and that already-known recipes can repeat; neither is visible in tables). Expected commissions: 8 for one named Orange, 12 for both Oranges of a region. Purple: about 5.3 for one named Purple.
- **Are they rare, so worth a premium?** No. Orange recipes are 800 Dawnium over the counter, so a commission drop is a small saving, not a rarity. Recipes themselves are not tradeable on the Trading Post; they appear in the Auction House (bid in Luminium, paid in Dawnium). Scarcity is real only for **Gold** (shop price plus map gate, no free route) and for **Purple** (no shop, so only luck).
- **Where this matters for stats.** Per RC003 the cheap +1% dishes are Purple, and those need commission luck (about 5 commissions per named recipe). Orange (+1.5%) can be bought for 800 or won at 12.5% a commission.
