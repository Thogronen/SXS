# Shop value: what to buy, what to skip (Bronze1, level 42, server day 4)

Data: `data\shop_value.csv` (1,356 rows, one per offer or quick-buy tier; columns documented below), constants in `data\shop_value_params.json`, generator `scripts\shop_value.py` (read-only on `sxs.db`). Labels: **T** = table-verified, **C** = code-verified (decompiled), **M** = user-measured, **U** = unverified / my inference.

## REVISION (tables only; your measurements dropped as requested)
Everything below that quotes tool values in R per D (428, 295, 357, 246, 214, 535 ...) came from your hit measurements and **is withdrawn**. What the tables alone give:
- **Stamina = 804 R per S (T):** gold tap 12 x 100 x 3.35 = 4,020 R, iron 12 x 10 x 3.35 = 402 ore (80.4 per S), sand 10 x 10 x 3.35 = 335, kill 150 BE x 3.35 = 502 (100 per S), each over 5 stamina, at shop prices (ore 10, sand 12, BE 8 R). The 3.35 is the table's Bronze1 multiplier; that tap rewards use it in the live game is the earlier sessions' reading (U).
- **A realm hit is a number of swings; the tables give the reward per swing, not the swings per hit.** Per swing (rules 13100/13104/13108/13116): 8 Raw Ore, 80 Rolla, 10 BE, 7 Chrono Sand; at x3.35 and shop prices that is 268, 268, 268 and 281 R, i.e. **about 270 R per swing in every realm** (the designers equalised them). Swings per hit depend on mop-up attack stats (server/props, not in the tables), so the **value of a tool is open**. Breaking a mine also pays (durability 90: 120 ore, 1,200 Rolla, 150 BE, 105 sand; Moment Sand mine 30 Rare Chrono Sand).
- **Break-even rule (replaces every tool verdict):** a 5-tool pack is worth buying while it costs at most 4.8 D per stamina-equivalent, i.e. while the pack price P in D satisfies **swings per hit >= P / 8**.

| Pack price | 40 | 50 | 60 | 100 | 150 | 200 | 300 |
|---|---|---|---|---|---|---|---|
| Swings per hit needed | 5.0 | 6.3 | 7.5 | 12.5 | 18.8 | 25 | 37.5 |

  Read the swing count off one of your own hits (the number is the only thing the tables cannot give). Lower price tiers (Vault 40-60 D, quick-buy tier 1) pass at 5-8 swings; tier 3 and up need 19+.
- **New (T): the Gold Pickaxe realm contains Dawnium Mines.** Rule 13001 picks Rolla Mine 90%, Dawnium Mine 5%, Abandoned Chest 5%; a Dawnium Mine pays 10 D per swing at 50% (else 80 Rolla) and 75 D when broken. That is 0.25 D per swing on average, so a Gold Pickaxe pack at k swings per hit returns about 1.25 k D (7 to 14 D for k = 6 to 11), a refund on the 40-60 D price. Appearance weights are table; per-hit pick is U.
- **Vault stamina free** now rests on the table alone (`PriceOffList [0]`, parser picks from the list). **Pass 200 D a day** rests on the table (`PeriodicDuration` 1, F022).
- Still valid because they are table-only: the Stellatie, badge, skill-shard, Rare Chrono Sand, arena, kingdom, Fatum Sigil, Guild Token rows, the quick-buy price lists, refresh costs, the 207.5 R per D rate, and the refresh verdict (skip). In the tables below read "tool value" as the swing rule above.

## 0. Findings that change the picture
1. **List prices are not what you pay.** `TbShopGoodsPriceOffInfo` gives each good a list of discount multipliers per rank, and the server code picks one uniformly at random (`ShopGoodsPriceOffInfoParser.GetPriceOff`: `list[RandomUtils.Range(0, Count)]`) (T+C; that the live shop calls it this way is U, but see the next line). The Vault stamina list is `[0]` = free, (the earlier session recorded 30 free as user-measured; not used as evidence here). So the earlier "30 stamina for 144 D" and "5 tools for 100 D" are list prices, not what you see.
   - Vault tools: `[0.4, 0.5, 0.6]` = 40, 50 or 60 D per pack of 5 (mean 50).
   - Vault Stellatie 2, Rare badge 20, Bond Trinket, Destiny Fruit: `[0.5]` = half price (Stellatie 50 D each).
   - Arena shop Covenite `[0.5]` (500 tokens), Kels Shard `[0.3]`. Traveling merchant: skills `[0.8, 0.5, 0.3]`, Stellatie packs `[0.5]` or `[0.8]`. Rolla shop: Stellatie, badges and Bond Trinket `[0.5, 0.4, 0.3]`; ore, sand, essence bundles `[1, 0.9, 0.8, 0.7, 0.6]`.
2. **The game prices everything on one scale.** Item sticker price `TbItemInfo.Price` is in D for premium goods (Stellatie 100, Rare badge 8, Bond Trinket 160, shard 15, voucher 450 = 30 x 15) and in Rolla for materials (ore 10, sand 12, Rare Chrono Sand 60, essence 8). The General shop sells the same goods in Rolla at exactly 207.5 R per sticker D at Bronze1 (Stellatie 20,750 R, 10 badges 16,600 R, Trinket 33,200 R) (T). That fixes the exchange rate **1 D = 207.5 R at Bronze1** (scales with rank).
3. **Quick-buy popup** (`TbQuickBuyInfo`, daily tiers, T): tools 5 per purchase at 60, 60, 100, 100, 150, 150, 200, 200, 250 then 300 D; Rolla 5,025 per purchase (1,500 x 3.35) at 30 D x5, 50 D x5, then 100 D; Stellatie 100 D, Rare badge 8 D, Bond Trinket 160 D, Golden Beetle 50 D, all unlimited; Arena Ticket 10 to 100 D, 8 a day. Stellatie is therefore **never scarce**: 100 D buys it any time. Only the discounted copies matter.
4. **Free Stellatie exist** (currencies that only come from play): Fatum Sigil shop 100 sigils each, unlimited (T); each kingdom shop 1,000 kingdom coins each, about 5 per shop (T); Legion shop 500 Guild Token (T); arena shop 1,000 tokens (T).

## 1. Units and rates used
| Quantity | Value | Status |
|---|---|---|
| 1 stamina, in R at Bronze1 | 804 (240 x 3.35; gold tap 4,020 R, iron 402 ore, sand 335, kill 502 BE per 5 S) | T (E008) |
| Tool value | about 270 R per swing in all four realms; swings per hit not in tables, so a pack is judged by the swing rule in the revision | T per swing, swings open |
| 1 D | 207.5 R | T |
| Daily Dawnium income used | 437 = 170 dailies + 200 pass + 27 weekly + 40 arena floor; without pass 237 | dailies T, pass M, arena floor T (rank unknown) |
| Shard value | Stellatie = 8.91 shard-equivalents (EV), 1 Stellatie at 50 D = 5.6 D per shard, at 100 D = 11.2 | EV U (`goddess_prayer.md`) |
| Arena tokens | 8 tokens per daily D of award, 1 token = 0.1 sticker D in the shop | T |
Caveat on "R": it converts everything to Rolla at shop parity. It is only a ruler; whether you value ore, Rolla or sand more depends on need (section 4).

## 2. Ranked buy list
Value per D uses the mean discount. "Par" = 207.5 R per D.

### BUY ALWAYS
| # | Offer | Price you pay | Limit / reset | Value | Notes |
|---|---|---|---|---|---|
| 1 | Vault stamina 30 (good 20101) | free (`[0]`, M) | 1 per day | 24,120 R | Claim daily; spend what is above 300 first (cap is 300 for regen, 1,200 hold) |
| 2 | Vault Iron Hammer 5 (20501) | 40-60 D (mean 50) | 1 pack per day, shown about 50% of days | worth it at 5-7.5 swings per hit (withdrawn: R per D) | Buy when your hits give that many swings |
| 3 | Vault Gold Pickaxe 5 (20502) | 40-60 D | same, 49% of days | same swing rule, plus the Dawnium Mine refund above | Rolla is the bottleneck for rank and equipment |
| 4 | Vault Stellatie 2 (21601) | 100 D for 2 (50 each) | 1 per day, shown 33% of days | 2x sticker | Stop per `goddess_prayer.md` rule |
| 5 | Traveling merchant Stellatie 3 or 5 at `[0.5]` (3011, 3012) | 50 D each | 1 per visit, visit trigger not in tables | 2x sticker | Keep a 250 D reserve for it |
| 6 | Arena shop Covenite (6003) | 500 tokens each (`[0.5]`) | 3 per week | Premium prayer, 5.0 tokens per sticker D | Free currency; first purchase of the week |
| 7 | Arena shop Stellatie (6002) | 1,000 tokens | 3 per week | par | After Covenite |
| 8 | Fatum Sigil shop Stellatie (7013) | 100 sigils | unlimited | par | Convert every 100 sigils; never buy skins (8,000 sigils) |
| 9 | Kingdom shop Stellatie | 1,000 kingdom coins | about 5 per kingdom shop, lifetime | par | Coins are a task by-product (150-500 per kingdom task) |
| 10 | Rolla shop Stellatie (10802), badges, Bond Trinket at `[0.5,0.4,0.3]` | 6,225 to 10,375 R | shown about 10% of days | up to 3.3x par | Buy at any discount while a Stellatie is useful |
| 11 | Rolla shop Rare Chrono Sand bundle (10429-10431) | 4,800 R mean (100 to 140 sand, 48 R each) | one bundle, any of three shown about 54% of days | 60 R sticker each | Rare Chrono Sand has no other table source than the Moment Sand mine; relic bless needs 3,200 at Silver 1 and 750 per relic at Bronze1 cap |

### BUY IF (condition)
| Offer | Condition |
|---|---|
| Vault Worn Knuckles / Sand Shovel pack | Swing rule (6.3 / 6.0 swings at the mean price). Knuckles only while skill-slot Battle Essence is the limit (114k BE for slots 41-50, `stamina_budget.md`); Shovel when relic levels or bless are next. |
| Quick-buy Iron Hammer tier 1 and 2 (60 and 100 D per 5) | Needs 7.5 and 12.5 swings per hit. Tier 3 (150 D) needs 18.8: skip. |
| Quick-buy Gold Pickaxe tier 1 (60 D) | Needs 7.5 swings per hit (Dawnium Mine refund helps). Tier 2 needs 12.5. |
| Quick-buy Sand Shovel / Worn Knuckles tier 1 (60 D) | 7.1 / 7.5 swings per hit; same conditions as the Vault versions. |
| Quick-buy Rolla tier 1 (30 D: 5,025 R = 6.25 S = 4.8 D per S, exactly break-even) | Only when Rolla blocks a promotion (Bronze2 36,200 R = about 260 D) or equipment. Tiers 2-3 (8 and 16 D per S) skip. |
| Skills at the traveling merchant (shop 56: Epic 450 D, Legendary 1,350 D list) | Discount 0.5 or better (Legendary 675 D = 7.5 D per shard; at 0.3: 405 D = 4.5 D per shard) and only if it is a skill in your class pool that you will rank. At 0.8 (12 D per shard) skip. |
| Vault Refined Ore (1 D each, 80 to 100% of list) | Only when the next equipment bless step is short. |
| Rolla shop Raw Ore / Chrono Sand bundle | Discount 20% or more AND Rolla spare after the next promotion reserve. At list price it is a straight swap at tap parity. |
| Arena shop treasure shard 63025 (400 tokens) and relic-shard boxes | Visible only for arena Season 5-8 with plane count >= 2 (T); check in game. Spend tokens here before Stellatie if an idle treasure is missing (sources: `systems_map.md`). |
| Arena shop Kels Shard (7,000 tokens at `[0.3]` = 2,100) | Only with a pet plan. |
| Legion shop (Guild Token) | Only if you are in a legion: Stellatie 500 tokens, 3 per week (`T`), Bond Trinket etc. at sticker x 10. |
| Skill Shard Voucher (item 4) shop | Each voucher = 30 shards of one chosen skill (sticker 450 D). Spend on a Legendary you will rank. |

### SKIP
- **Everything else in the Vault** (Epic/Rare badges, Bond Trinket, Destiny Fruit, Quest Scroll, Blessing Card, NPC gifts, Golden Beetle, Mirror, Rename Card): badges only feed relic chests and 7007/7008 already pay 40 Rare badges a day; Destiny Fruit and Quest Scroll have no sink in any table; NPC gifts recycle for 200 Rolla (T). Golden Beetle only when a gate needs it.
- **Quick-buy Rolla beyond tier 1; any tool beyond tier 2.**
- **Temporal Crystal 400 D** (92% of a day): bed speed-up yield per crystal not decoded (U).
- **Traveling merchant**: relic and Fantomon boxes (300 to 14,400 D), cooking (600 to 4,800 D), gifts, badges (sticker price, no verified power use).
- **Starfall Echo shop** (5 shards = 50 Echo, Echo = recycle of surplus shards): never pay 50-200 D to refresh it.
- **Prestige shop** (Medal of Honor, Nexus tournament only), **cosmetic Fatum Sigil goods**, **Summon Crystal pet shop** (pay events).
- **General shop food, water, Stone, Wood, Basic Treats, Battle Essence**: no verified need; quick-buy sells foods and water when a recipe needs them.

## 3. Daily and weekly routine for your state (Bronze1, level 42, day 4)
Reserve rule: end every day with at least **250 D** unspent (traveling merchant Stellatie x5 at 250, Vault Stellatie 100). With the pass you earn 437 D a day; the plan below spends about 370 D on its busiest day, mean about 335 D.

**Every day, in this order**
1. Claim all dailies (170 D) and the pass (200 D). Fatum Sigil and kingdom coins: turn every 100 / 1,000 into a Stellatie (stop rule in `goddess_prayer.md`).
2. Vault: take the free 30 stamina; buy the Stellatie pack if shown (100 D); buy Iron Hammer and Gold Pickaxe packs if shown (40-60 D each); Knuckles or Shovel only under their condition. Do not touch the rest.
3. Rolla shop: take a Rare Chrono Sand bundle if shown; take Stellatie, badges or Trinket at any discount if shown; Raw Ore only at 20% off with spare Rolla.
4. Quick-buy (when the popup shows these counts): Iron Hammer 2 packs at 60 D, Gold Pickaxe 2 packs at 60 D. A 3rd and 4th Iron Hammer pack (100 D each) only if D stays above the reserve.
5. Do the realm hits with all tools (hits cost no stamina).
6. Spend stamina above 300 first, then 5-stamina actions per `stamina_budget.md`.

**Once a week**: arena shop (reset weekday not in tables, U): Covenite x3 (1,500 tokens), then Stellatie with what is left. A rank at 5000th gives 320 tokens a day = 2,240 a week (covers Covenite x3 and 0.7 Stellatie); at 200th 640 a day = 4,480. Weekly tasks (190 D) and the 400-stamina task.

**Stop-and-check items**: if a merchant shows (trigger unknown) take Stellatie at 50 D, then skills at 0.5 or better. If the quick-buy popup does not show 60 D tiers, fall back to the Vault tools only (still 40-60 D).

## 4. What to save and what not to
- **Events do not need Dawnium.** The Christmas collab (Dec 18, activity 209) shop is priced in Starfrost Crest (task reward), Mystery Coin 120, Wheel Ticket 100, Rolla 20 per 1,000, outfits 600 each (T, shop 508); event gifts and gacha packs are real-money prices (`MoneyCostId` 3001+). Events pay about 30 D per gift, so there is nothing to hoard D for.
- **Save D for**: the 250 D reserve, a promotion Rolla gap (Bronze2 about 260 D if you quick-buy it), and Stellatie sales. Never hold more than the next three days of Vault Stellatie (100 D each) as idle reserve: the prayer stop rule, not Dawnium, limits Stellatie.
- **Save currencies that only buy one thing**: arena tokens (weekly stock is the cap, tokens left over are not lost per the table but weekly stock is), kingdom coins, Fatum Sigil (all go to Stellatie), Guild Tokens.
- **Rolla**: reserve the next promotion first (Bronze2 36,200 R), then spend on Rare Chrono Sand bundles; Rolla beats D for ore only at 20% off.

## 5. Best use of one Dawnium (tables only)
| Use | Value | Notes |
|---|---|---|
| Vault or merchant Stellatie at 50 D | 2.0x the game's own price (5.6 D per shard EV, U) | 1 day in 3 (Vault) |
| Vault tool pack at 40-60 D | worth it at 5-7.5 swings per hit (see revision) | Gold Pickaxe also refunds about 1.25 D per swing-per-hit |
| Quick-buy tool tier 1 (60 D) | 7.5 swings per hit | |
| Quick-buy tool tier 2 (100 D) | 12.5 swings per hit | |
| Rolla quick-buy tier 1 (30 D) | exactly stamina's list rate (4.8 D per S) | |
| Anything at sticker price | 207.5 R per D by definition | |
| Quick-buy tool tier 3+, Rolla tier 2+ | 19+ swings, 8+ D per S | skip |
Order of preference: Stellatie at 50 > tool packs at Vault price > quick-buy tier 1 > tier 2 (only with 12.5+ swings) > par items (only with a plan).

## 6. Assumptions
| Assumption | Status | Needs |
|---|---|---|
| Item sticker prices, shop prices, stock limits, discount lists, quick-buy tiers | table-verified (`TbShopGoodsInfo`, `TbShopGoodsPriceOffInfo`, `TbQuickBuyInfo`, `TbItemInfo.Price`) | |
| Discount is a uniform random pick from the list | code-verified in parser (`ShopGoodsPriceOffInfoParser.GetPriceOff`); server call site not in the decompile | **Confirm: what discounts does your Vault show today?** |
| Vault stamina free (`[0]`) | table + parser code |
| Quick-buy popup shows the tiers at 60 / 100 / 150 D and per-item counters | table-verified list; UI path and whether counters are per item **unverified** | **Confirm: when out of Iron Hammers, what does the popup offer and at what price?** |
| 1 D = 207.5 R | table-verified at Bronze1 (General shop vs sticker); changes with rank | |
| Stamina = 804 R; tool value | stamina table-verified; tool value needs the swings per hit, which the tables lack |
| Raw Ore and Gold are worth more to you than Battle Essence or sand now | planning judgement from `stamina_budget.md` (equipment 41-70 needs 530,850 ore + 1,061,700 Rolla) | |
| Stellatie = 8.91 shards, shard value 11.2 D | EV from published rates; unverified server rolls | |
| Shop appearance odds (Vault 33%/50%, Rolla Stellatie 10%, Rare Chrono Sand 54%) | simulation of group rules (weights, rank and day conditions) | assumes you can reach maps 11 and 12 only |
| Maps open are 11 and 12 | assumption from region notes | |
| Weekly/daily reset weekday and hour | not in tables | observe once |
| Arena token income by rank | table-verified per rank bracket; your bracket unknown | **Confirm: arena rank and daily award** |
| Traveling merchant appearance (3,600 s) | trigger not decoded | |
| Whether the shop UI refresh is available for the Vault | `UserRefresh` true but `RefreshCountsLimit` 0 and no price list: assume no refresh | |
| Daily tool use is not capped by a daily hit limit | not found in `TbMopUpDungeonInfo`; server could cap | **Confirm: is there a daily cap on realm hits?** |

## 7. CSV columns (`data\shop_value.csv`)
`shop_id` (1 General, 2 Vault, 20 Legion, 30 Arena, 31 Prestige, 50-58 traveling merchants, 102 Demon King, 111-164 kingdom shops, `QB` quick-buy) | `offer_id` | `item`, `count` | `currency`, `list_price`, `unit_price` | `discount_options`, `mean_discount`, `best_discount`, `expected_price`, `best_price` | `stock_per_reset`, `lifetime_limit`, `reset` | `availability`, `appear_prob_per_day` | `value_R_bronze1`, `value_basis`, `value_over_cost`, `R_per_D`, `share_of_daily_D` | `verdict` (BUY ALWAYS / BUY IF / SKIP / N/A) and `reason` | `status`.

## 8. Break-even rules (added on request): when is a purchase worth it versus spending stamina on the map
Basis: 1 stamina = 804 R (table values: gold tap 804 R, iron 80.4 ore, sand 67, kill 100 BE per stamina); 1 D = 207.5 R = 0.26 S; the game's own list price of stamina is 4.8 D per S (T). **Rule: buy with Dawnium while the pack costs 4.8 D per stamina-equivalent or less**; above that you do better spending stamina on taps and keeping the D.

| Pack (5 tools) | Swings per hit needed at price (40 / 50 / 60 / 100 / 150 / 200 D) |
|---|---|
| Any realm (about 270 R per swing) | 5 / 6.3 / 7.5 / 12.5 / 18.8 / 25 |
| Rolla 5,025 | no swings: 30 D = break-even, 50 and 100 D are not |
| Stellatie | no stamina price: 12.9 S of gold taps at 50 D, 25.8 S at 100 D, 10.3 S in the Rolla shop at the mean discount |

**Rolla ("gold") shop purchases versus mining.** Shop prices equal tap yield per stamina (ore 10 R, gold-tap 810 R per 81 ore), so there is no arbitrage at list price; the only gain is the discount, and stock is one bundle per type per day:
- Raw Ore bundle at Bronze1 (400-800 ore, list 4,000-8,000 R) costs 9.9 S of iron taps at the top size. Buying it at discount d saves 9.9 x (1 - d) S only if the Rolla is **not stamina-made**: with Rolla from gold taps you save just that fraction (1 to 4 S a day, under 2% of a day); with idle cart Rolla that you cannot otherwise use you save the whole 10 S. So buy the bundle when (a) Rolla is above the promotion reserve and the equipment need (equipment needs 2 Rolla per ore, so Rolla is only spare if the cart out-earns that), and (b) discount is 0.8 or better. Your measured cart Rolla per day would settle this (not measured; unverified).
- Rare Chrono Sand bundle: no tap exists, so any price below about 5 gold taps (about 20,000 R) per 100-140 sand is fine (list is 6,000-8,400 R).
- Battle Essence and Chrono Sand bundles: skip unless a skill slot or relic level is waiting on them (kills pay 100 BE per stamina).

**Refreshes (General shop 1)**: `RefreshCountsLimit` 10 a day, costing 4,000; 8,000; 12,000; 20,000; 30,000; 48,000; 80,000; 120,000; 160,000; 240,000 Rolla (T). **This replaces my earlier "skip all refreshes", which counted only Stellatie and Rare Chrono Sand and ignored the bundle discounts.** A refresh gives a whole new set of random slots, and the stock you already bought stays bought, so its value is the saving on everything useful in the new roll, not the difference to the old roll. Section 9 has the per-rank numbers; short version: worth it only while the refresh cost in stamina is below about 6-8 stamina, and only if Rolla is spare to spend on the bundles.

**Daily check for the Rolla shop (30 seconds)**: Stellatie shown? buy. Rare Chrono Sand shown? buy. Ore at 0.6-0.8 with spare Rolla? buy. Refresh only per section 9.

## 9. Rolla shop in full, and how every verdict moves with progress
Files: `data\shop_by_rank.csv` (per rank, from `scripts\shop_rank_table.py`), charts `notes\shop_value_charts.svg` (tool break-even line, refresh cost against saving by rank, bundle size and Stellatie price in stamina by rank). Stamina value at a rank = 240 x multiplier R (T).

**What the shop is (T, `TbShopInfo` 1, groups 10101-14001):** resets daily. Always on sale: Water 500 R and the map foods (Pepper 1,000 ... Topaz Cheese 9,000), unlimited. Random slots: Wood or Stone bundle (20 R each), one slot that is a Wood/Stone bundle 85% of the time and 15% the "special" group (Stellatie, 10 Rare badges, Bond Trinket from Bronze1; one of them, equal odds), a Raw Ore bundle (10 R each), a Chrono Sand bundle (12 R each; from Bronze1 the pool also holds Rare Chrono Sand at 60 R each), a Battle Essence bundle (8 R each), a Treats bundle (100 R each), and two more picks from those four bundle groups. Bundle size and price step up with rank bracket (Norank-Blackiron3, Bronze, Silver, Gold, Saint, Legend, Angel, Godtouched), so the bundle is the same stamina-size at every rank (about 7-10 stamina of the matching tap), while the stamina value of your Rolla grows with every sub-rank inside a bracket. Each bundle: stock 1, discount drawn from `[1,0.9,0.8,0.7,0.6]` (mean 0.8); Stellatie, badge, Trinket from `[0.5,0.4,0.3]`.

**By rank** (stamina S = 240 x multiplier R; "Stellatie S" = Rolla price at the mean discount 0.4 in stamina; bundle S = the largest Raw Ore bundle in stamina of iron taps; refresh 1 = 4,000 R in stamina; saving = expected saving of one new roll, all four bundle kinds plus Stellatie, in stamina; worth = how many of the 10 refreshes cost less than that saving, all bundles / Stellatie + ore + Rare Sand only):

| Rank | Multiplier | 1 S in R | R per D at par | Stellatie list R | Stellatie S | Largest ore bundle S | Refresh 1 S | Saving per roll S | Refreshes worth (all / core) |
|---|---|---|---|---|---|---|---|---|---|
| Blackiron1 | 1.6 | 384 | 105.0 | 10,500 | 10.9 | 9.1 | 10.42 | 6.93 | 0 / 0 |
| Blackiron3 | 2.65 | 636 | 105.0 | 10,500 | 6.6 | 5.5 | 6.29 | 5.48 | 0 / 0 |
| Bronze1 | 3.35 | 804 | 207.5 | 20,750 | 10.3 | 10.0 | 4.98 | 7.87 | 1 / 0 |
| Bronze2 | 4.15 | 996 | 207.5 | 20,750 | 8.3 | 8.0 | 4.02 | 6.35 | 1 / 0 |
| Bronze3 | 4.95 | 1,188 | 207.5 | 20,750 | 7.0 | 6.7 | 3.37 | 5.32 | 1 / 0 |
| Silver1 | 5.75 | 1,380 | 332.5 | 33,250 | 9.6 | 8.7 | 2.9 | 7.58 | 2 / 1 |
| Silver2 | 6.65 | 1,596 | 332.5 | 33,250 | 8.3 | 7.5 | 2.51 | 6.55 | 2 / 1 |
| Silver3 | 7.7 | 1,848 | 332.5 | 33,250 | 7.2 | 6.5 | 2.16 | 5.66 | 2 / 1 |
| Gold1 | 10 | 2,400 | 500.0 | 50,000 | 8.3 | 7.5 | 1.67 | 6.54 | 3 / 2 |
| Gold2 | 10.8 | 2,592 | 500.0 | 50,000 | 7.7 | 6.9 | 1.54 | 6.06 | 3 / 2 |
| Gold3 | 11.8 | 2,832 | 500.0 | 50,000 | 7.1 | 6.4 | 1.41 | 5.54 | 3 / 2 |
| Saint1 | 19 | 4,560 | 950.0 | 95,000 | 8.3 | 7.5 | 0.88 | 6.82 | 5 / 3 |
| Legend1 | 40 | 9,600 | 2000.0 | 200,000 | 8.3 | 7.8 | 0.42 | 6.69 | 6 / 5 |
| Angel1 | 70 | 16,800 | 3500.0 | 350,000 | 8.3 | 7.7 | 0.24 | 7.1 | 7 / 7 |
| Godtouched1_1 | 100 | 24,000 | 3500.0 | 350,000 | 5.8 | 8.1 | 0.17 | 7.04 | 9 / 8 |

Reading it:
- **Inside a bracket the Rolla shop gets cheaper in stamina as you promote** (Bronze1 to Bronze3: Stellatie 10.3 S to 7.0 S, refresh 1 from 5.0 S to 3.4 S) because prices step only per bracket. Buy Stellatie at any discount; buy bundles late in the bracket.
- **Refresh rule:** buy everything useful in the roll, then refresh while the next refresh costs less than the saving (about 6-8 S, 4-5 S for the core set). At Bronze1 that is refresh 1 only and only for all bundles (4,000 R = 5.0 S against 7.9 S of saving, but the saving needs about 20,000 R of spare Rolla to spend on the bundles; for the core set it is not worth it at Bronze1-3). From Silver1 two refreshes, Gold three, Saint five, Legend six, Angel seven. The costs double, so the 3rd refresh at Bronze1 is already 14.9 S.
- **D per stamina at par** (R per D / stamina R): 0.26 S per D at Bronze1, 0.21 at Gold1 and from Saint1 on, equal to the list price 4.8 D per S. Stellatie at 50 D is therefore worth 12.9 S at Bronze1 and 10.4 S from Gold1.
- **Tool packs do not move with rank**: the swing rule (price / 8) holds at every rank because a swing and a stamina point both scale with the multiplier.
- **What moves with progress:** Rare Chrono Sand appears from Bronze1; sand bundles are missing from Angel; Trinket and Rare badge only from Bronze1; bundle sizes jump at each bracket; the promotion Rolla (20,000 to 36,200 to 51,700) competes with spare Rolla, so "spare" shrinks right before a promotion.
- Status: prices, brackets, discount lists, refresh costs T; rolls are a simulation (3,000 per rank) of the group rules (U); "saving" counts bundles at tap parity, so it is a real gain only for bundles you would use.

## 10. Rank x discount tables (stamina units; 1 S = 240 x multiplier R)

**A. Largest Raw Ore bundle: stamina saved against tapping iron, by rank and discount shown.** Saving = bundle S x (1 - d). Realised only with spare (non-stamina) Rolla; if the Rolla came from gold taps you save exactly this, otherwise the whole bundle size (column d=1.0 is the bundle size, no saving).

| Rank | Bundle S | d=0.9 | d=0.8 | d=0.7 | d=0.6 |
|---|---|---|---|---|---|
| Bronze1 | 10.0 | 1.0 | 2.0 | 3.0 | 4.0 |
| Bronze2 | 8.0 | 0.8 | 1.6 | 2.4 | 3.2 |
| Bronze3 | 6.7 | 0.7 | 1.3 | 2.0 | 2.7 |
| Silver1 | 8.7 | 0.9 | 1.7 | 2.6 | 3.5 |
| Silver2 | 7.5 | 0.7 | 1.5 | 2.3 | 3.0 |
| Silver3 | 6.5 | 0.6 | 1.3 | 2.0 | 2.6 |
| Gold1 | 7.5 | 0.7 | 1.5 | 2.3 | 3.0 |
| Gold2 | 6.9 | 0.7 | 1.4 | 2.1 | 2.8 |
| Gold3 | 6.4 | 0.6 | 1.3 | 1.9 | 2.6 |
| Saint1 | 7.5 | 0.7 | 1.5 | 2.3 | 3.0 |
| Legend1 | 7.8 | 0.8 | 1.6 | 2.3 | 3.1 |
| Angel1 | 7.7 | 0.8 | 1.5 | 2.3 | 3.1 |

**B. Rolla-shop Stellatie: stamina cost at each discount shown, against the 50 D Vault/merchant Stellatie in stamina (✓ = cheaper than that).**

| Rank | 50 D Stellatie S | d=0.5 | d=0.4 | d=0.3 |
|---|---|---|---|---|
| Bronze1 | 12.9 | 12.9 | 10.3 ✓ | 7.7 ✓ |
| Bronze2 | 10.4 | 10.4 | 8.3 ✓ | 6.2 ✓ |
| Bronze3 | 8.7 | 8.7 | 7.0 ✓ | 5.2 ✓ |
| Silver1 | 12.0 | 12.0 | 9.6 ✓ | 7.2 ✓ |
| Silver2 | 10.4 | 10.4 | 8.3 ✓ | 6.2 ✓ |
| Silver3 | 9.0 | 9.0 | 7.2 ✓ | 5.4 ✓ |
| Gold1 | 10.4 | 10.4 | 8.3 ✓ | 6.2 ✓ |
| Gold2 | 9.6 | 9.6 | 7.7 ✓ | 5.8 ✓ |
| Gold3 | 8.8 | 8.8 | 7.1 ✓ | 5.3 ✓ |
| Saint1 | 10.4 | 10.4 | 8.3 ✓ | 6.2 ✓ |
| Legend1 | 10.4 | 10.4 | 8.3 ✓ | 6.2 ✓ |
| Angel1 | 10.4 | 10.4 | 8.3 ✓ | 6.2 ✓ |

**C. General shop refresh k: cost in stamina, ✓ when it is below the expected saving of one new roll (all bundles + Stellatie; the saving needs spare Rolla for the bundles).**

| Rank | Saving S | #1 | #2 | #3 | #4 | #5 | #6 | #7 |
|---|---|---|---|---|---|---|---|---|
| Bronze1 | 7.9 | 5.0 ✓ | 10.0 | 14.9 | 24.9 | 37.3 | 59.7 | 99.5 |
| Bronze2 | 6.3 | 4.0 ✓ | 8.0 | 12.0 | 20.1 | 30.1 | 48.2 | 80.3 |
| Bronze3 | 5.3 | 3.4 ✓ | 6.7 | 10.1 | 16.8 | 25.3 | 40.4 | 67.3 |
| Silver1 | 7.6 | 2.9 ✓ | 5.8 ✓ | 8.7 | 14.5 | 21.7 | 34.8 | 58.0 |
| Silver2 | 6.5 | 2.5 ✓ | 5.0 ✓ | 7.5 | 12.5 | 18.8 | 30.1 | 50.1 |
| Silver3 | 5.7 | 2.2 ✓ | 4.3 ✓ | 6.5 | 10.8 | 16.2 | 26.0 | 43.3 |
| Gold1 | 6.5 | 1.7 ✓ | 3.3 ✓ | 5.0 ✓ | 8.3 | 12.5 | 20.0 | 33.3 |
| Gold2 | 6.1 | 1.5 ✓ | 3.1 ✓ | 4.6 ✓ | 7.7 | 11.6 | 18.5 | 30.9 |
| Gold3 | 5.5 | 1.4 ✓ | 2.8 ✓ | 4.2 ✓ | 7.1 | 10.6 | 16.9 | 28.2 |
| Saint1 | 6.8 | 0.9 ✓ | 1.8 ✓ | 2.6 ✓ | 4.4 ✓ | 6.6 ✓ | 10.5 | 17.5 |
| Legend1 | 6.7 | 0.4 ✓ | 0.8 ✓ | 1.2 ✓ | 2.1 ✓ | 3.1 ✓ | 5.0 ✓ | 8.3 |
| Angel1 | 7.1 | 0.2 ✓ | 0.5 ✓ | 0.7 ✓ | 1.2 ✓ | 1.8 ✓ | 2.9 ✓ | 4.8 ✓ |

**D. Tool pack (5 tools): the swings per hit you need = price / 8 (same at every rank).** See the table in the revision section; Vault 40/50/60 D need 5 / 6.3 / 7.5, quick-buy tiers 60 / 100 / 150 / 200 D need 7.5 / 12.5 / 18.8 / 25.

## 11. Update: 1 swing per hit, and items not valued
- **User-stated, not table-derived:** one tool hit = 1 swing (tools break after one hit). This conflicts with the earlier 428-ore hit measurement (about 16 swings at 26.8 ore each); the earlier figure is not used. At 1 swing a hit returns about 268 R (0.33 S), so a 5-tool pack returns 1.7 S. Every Vault and quick-buy tool pack (40-300 D = 8-62 S) fails the break-even by a wide margin: **skip all tool packs**. The Gold Pickaxe Dawnium Mine refund (about 0.25 D per swing, 5% of mines) does not change this.
- Chart: `notes\shop_value_chart2.svg` (cost against value per offer, and pack value against swings per hit).
- **Quest Scroll** (Vault 20801, 96 D mean, shown daily, 1 a day): not valued, no sink in the item tables; quests are a separate topic. Left as SKIP until a quest session values it.
- Other Vault offers not worth a Dawnium: NPC gifts (recycle for 200 R), Blessing Card, Rename Card, Mirror, Epic badges, Destiny Fruit (no sink found), Golden Beetle only when a gate needs it.

## 12. Correction: the 428 was a stamina hit; the tool hit is 268
- **User correction:** 428 Raw Ore was one **stamina** (iron tap) hit, which the table predicts at 12 x 10 x 3.35 = 402 (F068 and the stamina_budget.md lines that call it a realm hit are wrong). One **tool hit** on the Raw Ore realm pays **268 ore** (user-measured, level 42, Bronze1). Section 11's "1 swing per hit" is withdrawn.
- 268 = 80 x 3.35 = **10 swings** of the table's 8 ore, so k = 10 (derived from one reading; the other three realms are assumed the same, since the table pays about 270 R per swing in all four).
- A tool is worth 2,680 R = 3.3 S; a 5-pack is worth 16.7 S, about **80 D** at 4.8 D per S. Break-even price 80 D.

| Pack | Cost | Verdict at 10 swings |
|---|---|---|
| Vault pack 40-60 D | 8-12.5 S | **Buy** (gain 4-8 S; shown about 50% of days per kind) |
| Quick-buy tier 1 (60 D), tier 2 (100 D) | 12.5 / 20.8 S | Tier 1 buy, tier 2 skip |
| Tier 3 and up (150-300 D) | 31-62 S | Skip |

- Rank scaling: swings per hit stay 10 if the realm pays rule count x multiplier like the taps (unverified), so the 80 D break-even holds at every rank. Re-read one hit after each rank-up.
- `scripts\shop_value.py` now uses K_USER = 10 (Vault packs BUY ALWAYS, quick-buy tier 1 BUY IF, the rest SKIP); `data\shop_value.csv` regenerated. The chart `shop_value_chart2.svg` still shows the old 1-swing case and is superseded.

## 13. All four realm hits measured (user, Bronze1, level 42, one tool hit each)
| Realm (tool) | Hit | Base (/3.35) | Table per swing | Swings | Worth in R | Pack of 5 | Break-even pack price at 4.8 D per S |
|---|---|---|---|---|---|---|---|
| Raw Ore (Iron Hammer) | 268 ore | 80 | 8 ore | 10 | 2,680 | 16.7 S | 80 D |
| Rolla (Gold Pickaxe) | 2,680 Rolla | 800 | 80 Rolla | 10 | 2,680 | 16.7 S | 80 D |
| Battle Essence (Worn Knuckles) | 536 BE | 160 | 10 BE (15 for big gnolls) | 16, or 10.7 at 15 | 4,288 | 26.7 S | 128 D |
| Chrono Sand (Sand Shovel) | 257 sand | 76.7 | 7 sand | 11 | 3,084 | 19.2 S | 92 D |
- Swings are a derived label, not a game term; they differ by realm, so the multiple is not a constant 10 (the "break-even = price / 8 swings" rule stands per realm; use the break-even price column).
- **Buy at or below the break-even price:** Vault packs (40-60 D) all four; quick-buy tier 1 (60 D) all four; tier 2 (100 D) only Worn Knuckles; tier 3+ none. Pack value is in stamina at 804 R each (ore 10 R, BE 8 R, sand 12 R shop prices).
- Gold Pickaxe also may hit a Dawnium Mine (table: 5% of mines); not counted.
- Unverified: that these hits stay constant (they depend on your server-side mop-up stats and may change with rank, level or gear: re-read one hit after each change); one hit per realm measured.

Note: ranks in this file and in the tables above use the table names; in game they read Apprentice (Blackiron), Elite (Bronze), Expert (Silver), Champion (Gold), Master (Saint), Paragon (Legend), Saint (Angel), Ethereal (Godtouched). The user is **Elite I = Bronze1**. `data\shop_by_rank.csv` has an `in_game_rank` column.

## 14. Hoarding tools, the forum buy patterns, and what the season end needs
- **Tools are bankable, stamina is not (T).** Items 100-103 have no time limit and no count limit (`TbItemInfo` ItemTimeLimitInfo and ItemCountLimitInfo empty); stamina regenerates to a cap of 300 and spills past it. A banked tool pays the multiplier of the rank you are in when you use it (table 6: Elite I 3.35, Elite III 4.95, Expert III 7.7, Champion I 10), so a tool kept until Expert III pays 2.3 times as much as at Elite I (1.5 times at Elite III).
- **Daily limits make the cheap packs perishable (T):** Vault pack stock 1, shown about half the days; quick-buy ladder 60, 60, 100, 100, 150, 150, 200, 200, 250, then 300 per purchase per tool kind per day. A cheap pack not bought today is gone, so buy the cheap ones daily and bank them; do not buy past the break-even (80 / 80 / 128 / 92 D for ore / Rolla / Battle Essence / sand at Elite I prices; the tool and Dawnium sides do not both scale with rank, so the break-even only rises if the hit does).
- **Forum digit patterns (F, order and unit not defined in the thread):** "2222" base, whales "4224" or "6444"; the user mentions 6446, 6226, 6646, 4424. If a digit is the number of quick-buy purchases per day for a realm, the ladder gives 2 = 120 D, 4 = 320 D, 6 = 620 D per realm: 2222 = 480 D/day, 4424 = 1,080 D/day, 6226 = 1,480, 6446 = 1,880, 6646 = 2,180, against our income of 437 D/day with the pass. That fits a paying player, not us; nothing in the tables says what the digits mean (U).
- **What the end of Season 1 rewards (T, `TbAstrologicalSeasonConfig`):** score = 100 per player level + 38 per equipment level + 57 per relic level + 13 per skill level + 14 per pet level (bless levels count), Season currency = score / 100 + 10. Caps at Expert III: equipment 100 + 140 bless, skill 170, relic 17, player 100 + 70. Bless levels reset at season end (H11, T). Season 1 runs server days 12-46 (tables, `progression.md`).
- Per-level score per material (so the realm worth for score): sand (relics, 57 per level, but needs the relic cap to rise), ore (equipment, 38), Battle Essence (skills, 13), Rolla (all). The needed materials to reach the caps are not computed here.

## 15. The Dawnium wiki (query it, do not re-read this note)
`python scripts\shop_q.py <command>` reads `data\shop_wiki.db` (rebuild with `python scripts\shop_wiki.py` after `shop_value.py` and `shop_rank_table.py`). Commands: `plan` (daily routine in order), `buy`, `skip`, `find <item>`, `rank "Elite I"`, `rules <topic>`, `income`, `sinks`, `measure`, `assume`, `sql "<select>"`. Tables: offers (1,356 rows, `eligible_now` = available at Elite I with maps 11 and 12 open), rank_table, rank_names, measurements, rules, assumptions, dawnium_income, dawnium_sinks, daily_plan. Expected daily Dawnium spend on the Vault buys: about 133 (of 437 income). The non-shop sinks are valued in section 17.

## 16. Master table by rank (in-game names; built by `scripts\shop_wiki.py`, query `shop_q.py ranks`)
Assumptions: 190 stamina a day (120 regen + 30 Vault + 40 from tasks 7005/7012; Growth Acceleration not counted), all stamina into gold taps for the Rolla column, free daily tool hits 25 (ore 5, Rolla 5, Battle Essence 5, sand 10; sand tasks are map-gated), your Elite I hits scaled by the rank multiplier (hits at other ranks are not measured), cart base only (level growth unresolved).

| Rank | Mult | 1 stamina in Rolla | Gold taps, a day (Rolla) | Free tool hits, a day (stamina) | Rolla to promote out | Days of gold taps to pay it | Vault Stellatie 50 D (stamina) | Rolla-shop Stellatie, mean (stamina) | Refreshes worth |
|---|---|---|---|---|---|---|---|---|---|
| Elite I | 3.35 | 804 | 152,760 | 98 | 36,200 | 0.2 | 12.9 | 10.3 | 1 |
| Elite II | 4.15 | 996 | 189,240 | 98 | 51,700 | 0.3 | 10.4 | 8.3 | 1 |
| Elite III | 4.95 | 1,188 | 225,720 | 98 | 64,800 | 0.3 | 8.7 | 7.0 | 1 |
| Expert I | 5.75 | 1,380 | 262,200 | 98 | 110,900 | 0.4 | 7.5 | 9.6 | 2 |
| Expert II | 6.65 | 1,596 | 303,240 | 98 | 115,500 | 0.4 | 6.5 | 8.3 | 2 |
| Expert III | 7.7 | 1,848 | 351,120 | 98 | 179,800 | 0.5 | 5.6 | 7.2 | 2 |
| Champion I | 10 | 2,400 | 456,000 | 98 | 215,800 | 0.5 | 4.3 | 8.3 | 3 |
| Master I | 19 | 4,560 | 866,400 | 98 | 433,200 | 0.5 | 2.3 | 8.3 | 5 |
| Paragon I | 40 | 9,600 | 1,824,000 | 98 | 912,600 | 0.5 | 1.1 | 8.3 | 6 |
| Saint I | 70 | 16,800 | 3,192,000 | 98 | 1,690,000 | 0.5 | 0.6 | 8.3 | 7 |

**What does not change with rank (T/M):** the buy-or-skip list, because a swing, a stamina point and a tool all scale with the same multiplier and Dawnium is priced in a fixed 4.8 per stamina. The break-even tool-pack prices stay 80 (ore), 80 (Rolla), 92 (sand), 128 (Battle Essence) Dawnium.

| Buy (Dawnium use, by value) | At what cost | Skip |
|---|---|---|
| Vault stamina x30 | free | Quick-buy tool tiers above break-even (150 D and up; 100 D except Worn Knuckles) |
| Vault Stellatie x2 | 100 D (1 day in 3) | Rolla quick-buy tier 2+ (8 D per stamina and up) |
| Vault tool pack x5, Worn Knuckles first | 40-60 D (half the days) | Starfall Echo refreshes, Quest Scroll, NPC gifts, Destiny Fruit, cosmetics |
| Quick-buy tier 1 tool pack, Worn Knuckles first | 60 D, 2 a day per kind | Auroral badges (Epic 75/5) unless a relic chest is next |
| Rolla shop Stellatie, Rare Chrono Sand (Rolla) | 30-50% of list when shown | Battle Essence, Chrono Sand, Treats bundles unless a level needs them |
| Quick-buy Rolla tier 1 | 30 D for 5,025 R x(rank/3.35), only if Rolla blocks | Wood and Stone bundles |

**What changes with rank:** Stellatie in stamina falls in the Vault (12.9 stamina at Elite I, 4.3 at Champion I, 1.1 at Paragon I) because a stamina point is worth more Rolla; the Rolla-shop Stellatie stays 7-10 stamina; the refresh count rises (1 to 7); promotion Rolla is under one day of stamina at every rank, so promotion is gated by rank items and server-day windows, not by Rolla.

**If you do not use the tools (bank them):** supply is stamina plus the cart. Cart base per day (T): 24,000 Rolla, 2,400 ore, 1,920 sand; stamina into taps gives 120 x multiplier ore per 5 stamina (iron) or 4,020 Rolla at Elite I. For equipment 41-70 (530,850 ore, `stamina_budget.md`) that is about 35 days of all stamina (190 a day) in iron taps; the cart alone would take about 220 days. Stamina plus cart is the real engine; tools are the extra, not the base.

## 17. Non-shop Dawnium sinks, valued (Elite I; `python scripts\shop_q.py sinks` and `plan`)
Value basis: 1 stamina (S) = 804 Rolla (R) = 4.8 Dawnium (D). Premium items at their sticker price (`TbItemInfo.Price`), materials at R / 804. Sticker is the game's own price, not proof you need the item. T = table, C = code, M = measured, U = unverified.

| Sink | Cost (limit) | Gain per purchase | Value | Verdict |
|---|---|---|---|---|
| Daily dungeon, 1st paid entry, Hard grade S | 100 D (2 paid a day, max 4 total) | set piece 7.5% or 12 set shards (100 = 1 piece), about 400-500 Raw Ore, possible gear drops (T; drops every room U) | about 138 D = 29 S = 23,000 R | BUY IF you get S on Hard and still need the set |
| Daily dungeon, Normal or lower grade | 100 D | set piece 5% or 8 shards (B 6, D 4), about 270-335 ore | about 94 D = 19.5 S | SKIP |
| Daily dungeon, 2nd paid entry | 150 D | same | 94-138 D | SKIP |
| Arena ticket, 1st a day | 10 D (ladder 10,15,20,30,40,60,80,100) | 100 tokens on a win, 50 on a loss, rank climb | 10-20 D = 2.1-4.2 S | BUY IF it climbs a bracket or weekly stock is not covered |
| Arena tickets 2-8 | 15-100 D | same | a bracket held a week = +10 D and +80 tokens a day, about 126 D | BUY IF it moves you up a bracket you can hold; else SKIP |
| Battle pass level, premium owned | 100 D | the level on both tracks | 130+ D every level 1-50, mean about 300; level 51+ only 40 | BUY, on the pass's last day (user owns premium) |
| Battle pass level, free only | 100 D | mostly 30 D of goods | mean about 39 D (150 at levels 15/25/45) | SKIP |
| Guild implement rental | 150 D a day (level 3: 450) | +25% Guild Token (2 per 60 s base, C), +20% guild gather | at most 144 D (AFK all day) | SKIP |
| Guild donation 2nd / 3rd / 4th-5th | 20 / 50 / 100-200 D (1st free) | 300 Guild Token, 10 activity | 60 D | 20: BUY; 50: BUY IF short of tokens; rest SKIP |
| Bond Trinket (quick-buy 160, Vault 80) | unlimited | 1 Fantomon draw | about 116 D = 24 S | SKIP quick-buy; keep the daily one |
| Home visit shop (found; not in `offers`) | 1 random offer a day, 50-90% of list | tools, Stellatie, Covenite, badges, Trinket | against sink values above | BUY Stellatie and Knuckles at any discount, Sand to 90%, Hammer/Pickaxe to 80%, Covenite at 50%; skip the rest |
| Retrieve missed delegate order | 40 D | that order: e.g. 4 tool packs (380 D), 1 Stellatie (100), Destiny Fruit or skill shards | 100-380 D | BUY IF tools or Stellatie |
| Retrieve missed dungeon entry | 100 / 150 D | full reward | as the entry | same verdict as buying |
| Arena refresh 20, guild rename 1,000, Echo refresh 50, Quest Scroll 96 | | no item or no known use | 0 | SKIP |

**How each works**
- *Dungeon reward* depends on the dungeon (your map's set), difficulty and the battle grade S-D, not clear time as such (grade comes from a battle score; T for grade tables, U for the score formula). Ore is not rank-scaled. Extra entries add no season score: that uses your best difficulty and grade.
- *Arena:* points build up over time, faster at a higher rank (ScoreRatio 100 at rank 1, 33 at 5,000), and daily D and season rewards are ranked by points. No points cap found; defence tokens cap at 500 a day. Season Monday 08:00 to Sunday 07:00. So climb early and hold. Free tickets come 1 per 5 h up to 20 (about 33 a week), 1,700-3,400 tokens; with 2,240 a week from rank 5,000 that covers most or all of the 4,500 for Stellatie x3 and Covenite x3 (both weekly).
- *Guild shop* (Guild Token, weekly): Stellatie 500 (3 a week, best), Trinket 400, Rare badge x10 400, pet materials 640-4,200, Lucky Ticket 1,500. The free donation alone gives 2,100 a week, enough for the 3 Stellatie, so the rental's extra tokens buy little.
- *None of the open questions changes a verdict except the dungeon grade and arena rank.*
- *Bond Trinket:* from the daily task 7009 (level 40), achievements, events and shops; only use is chest 6003 (Fantomon draw): 0.8% legendary, 5% epic, 15% legendary shards x3, 9% epic shards x3, 66% materials, 4.2% Summon Crystal; no better pool on the 10th draw. Pet levels weigh 14 in the season score (near the bottom).

**Still to confirm**
1. Premium battle pass owned (user, 2026-12-15). Still needed: its current level and end date.
2. Which daily dungeon grade do you get on Normal and Hard, and does every combat room drop ore?
3. Are you in a guild? How many Guild Tokens a day do you get from AFK, and does the rental button show 150?
4. Your arena rank and whether ticket purchase shows the 10 D price.
5. Dungeon room gear drops: chance unknown, not counted (rare 10, epic 50, legendary 200, Lavaborn piece 600 D each).
6. Is the home visit shop open for you?


## 18. Correction: banked tools are worth more, so the break-even is higher than section 13 says
Section 13's break-evens (80 / 80 / 92 / 128 D for ore / Rolla / sand / Battle Essence) value a tool used **at Elite I**. A banked tool pays at the rank of use (T: multiplier 3.35 Elite I, 7.7 Expert III). Used at Expert III it returns 2.3x as much, so against Dawnium spent on something consumed now the break-even is about **184 / 184 / 212 / 294 D**: quick-buy tier 2 (100 D) and tier 3 (150 D) pass. Against simply buying at the later rank nothing changes; the reason to buy early is that each day's cheap tiers expire.
Order of buying (cheapest per hit first): Vault 40-60, then tier 1 (60), then tier 2 (100), then tier 3 (150) only with Dawnium left over. All four kinds through tier 3 would cost 4 x 620 = 2,480 D a day against about 437 income, so tier choice is a budget question. Assumes hits scale with the multiplier (U beyond Elite I) and that you can use the material (relic cap limits sand).

## 19. Quest Scroll and affinity gifts (correction: the scroll does have a use)
- **Quest Scroll** = item 117 = `DelegateTaskAddCountItemId` (T): it adds one delegate order (commission). Order pool weights `DelegateTaskRefreshWeights` (T): groups 51xx 60%, 52xx 30%, 53xx-59xx about 10% together. Estimated sticker value of the rewards (my expansion of the reward rules, no eligibility filter, x3.35 on rank-scaled rules; U): 51xx 87 D, 52xx 91 D (mostly Rare Auroral badges, currencies, ingredients), 53xx/54xx about 210 D (Star Wish, Destiny Fruit, Legendary skill shards, tools), 56xx+ 380-900 D; average 135 D. Orders also give about 120 affinity to the publisher. Vault price 96 D mean: about break-even, much of the common value is badges you already get.
- **Affinity gifts** (T): friendship 160 (30 D sticker) / 800 (150 D) / 2,400 (1100, 1101). **Correction:** affinity level also raises YOUR stats: every partner's friendship props are merged into the player (C, `NpcFriendshipLevelPropChunck`); capped by sub-rank (T, `TbNpcFriendshipLevelInfo.SubRankLimit`); level 2 = 300, level 3 = 650 affinity. Stat gain per level not computed. Verdict: open, not a flat skip; a permanent stat source (partners were about 6,000 of 85.8k rating, `rating_equip_relic.md`). Rating per gift not computed; recycle value 200 R.
- **Tools at full price:** no. Above the banked break-even (ore/Rolla 184, sand 212, Battle Essence 294 D) skip; 250 D passes only Battle Essence, 300 D none.

## 20. Affinity gifts: cost per level is known, stat gain per level is not (SUPERSEDED by section 21)
- T: cumulative affinity (first partner's row) L2 300, L5 1,500, L10 4,100, L20 10,600, L30 19,750, L40 32,410, L50 49,010, L60 69,970, L80 127,950. Gifts: 30 D sticker = 160, 150 D = 800 (both about 6.7 affinity per D at the Vault's 24 / 120 D). Vault cost: L1-10 about 615 D, L10-20 about 975 D, L40-50 about 2,500 D per partner. A delegate order gives about 120 affinity (about 18 D worth).
- **Not computable:** the stats per level need each partner's `LevelPropId` and gift preferences, both in `TbNpcInfo`, one of the four tables that did not decode (README). Preference gifts may give more than the listed affinity (U).
- To measure instead: note a partner's affinity level and your stats, give gifts until it levels, note the change; or decode `TbNpcInfo`.

## 21. Affinity gifts, computed (replaces sections 19-20 on affinity)
`TbNpcInfo` now decodes (the gap was only a missing `UnityEngine.Vector3` for the dumper, `scripts/dumper/stub_unity`), so all 620 tables are in `sxs.db`. Recompute: `python scripts\affinity.py bands|curves|partners` (per-partner list in `data\affinity_partners.csv`). Labels: T table, C code, M user-measured, U unverified or inferred.

**Mechanics**
- Each raisable partner (`CanDevelop`) has a stat curve `LevelPropId` (5000-5018, T), and every met partner's stats at its affinity level are added to YOURS (C, `NpcFriendshipLevelPropChunck`). Two tiers that matter: **Special** (curves 5003, 5004, 5015, 5016) and **Common** (5000-5014); Special gives 1.6x the rating for the same affinity (T). Star God partners (map 19) are not considered.
- Gift affinity = gift value x factor (C, `NpcGiftInfoParser`): **journal of that partner x2, preferred category x1.25, anything else x1** (T: `GiftPreferenceDict`; default factor 1). Categories: Book 1100-1105, Valuables 1110-1115, Daily goods 1120-1125, Flower 1130-1135. Star God partners accept preferred gifts only.
- Gift values: blue 160 (30 D sticker), purple 800 (150 D), orange 2,400 (450 D), journal 2,400 = 4,800 for its owner (T). All colours cost the same per affinity.
- Vault price is sticker x one of 1.0/0.9/0.8/0.7/0.6 (mean 0.8, T): about 8.3 affinity per D on a preferred gift, 6.7 on a non-preferred one.
- Cap: Elite I (Bronze1) stops at affinity level 50 = 49,010 (T). Curve is the same for every non-Star-God partner: L2 300, L10 4,100, L20 10,600, L30 19,750, L40 32,410, L50 49,010, L60 69,970, L70 96,020.

**Rating per level and per Dawnium** (weights T `TbPropCfgInfo`; flat stats are exact and are about 90% of the total; percent stats use base rating 17,800, U inferred). Preferred gift at mean Vault price:

| Affinity band | Affinity | Vault D per partner | Special: rating gained / per 100 D | Common: rating gained / per 100 D |
|---|---|---|---|---|
| 1 to 2 | 300 | 36 | 86 / 240 | 54 / 149 |
| 2 to 10 | 3,800 | 456 | 941 / 206 | 637 / 140 |
| 10 to 20 | 6,500 | 780 | 1,813 / 233 | 1,213 / 156 |
| 20 to 30 | 9,150 | 1,098 | 2,483 / 226 | 1,600 / 146 |
| 30 to 40 | 12,660 | 1,519 | 3,430 / 226 | 2,189 / 144 |
| 40 to 50 | 16,600 | 1,992 | 4,544 / 228 | 2,878 / 145 |
| 50 to 60 (Elite II) | 20,960 | 2,515 | 5,895 / 234 | 3,733 / 148 |

At 40% off multiply the per-100-D figure by 1.33; non-preferred gifts give 0.8 of it. The rate is nearly flat across bands, so there is no "stop at level X" point. Cumulative rating of one Special partner: L10 about 1,160, L30 5,455, L50 13,430; Common L50 8,610 (Attack-line) (T + U percent part).
Check against the screen: companions showed 6,061 flat rating (M, section 9 of `rating_equip_relic.md`), consistent with roughly 6-8 partners near level 10.

**Compared with the other Dawnium uses (sections 13-20)** (U: cross-currency, rating per Rolla from `rating_equip_relic.md`)
| Use of 100 D | Rating |
|---|---|
| Tool packs at 50 D turned into Rolla, then relic levels (40-80 per 1,000 R; needs sand too) | about 1,100-2,100 |
| Gear upgrades past +40 (about 10 per 1,000 R) | about 270 |
| Gift to a Special partner | about 230 (310 at 40% off) |
| Gift to a Common partner | about 145 (190 at 40% off) |
Stellatie, guild donation, pass levels and dungeon entries have no computed rating.

**Verdict**
1. **Never recycle a gift** (200 R). A blue preferred gift is 200 affinity, about 55 rating on a Special partner, against about 8-16 rating for 200 R spent on relics. Give every free gift.
2. **Do not buy gifts with Dawnium while cheap tool packs, Vault Stellatie 50 D or the guild donation are open.** It is about as good as deep gear upgrades and far below the tool-and-relic route. It is permanent, so it is a fair use of surplus Dawnium above the forum's 1,000 reserve.
3. If buying: **a Special partner, its preferred category, at 30-40% off** (18-21 D blue, 90-105 D purple). Check the price before buying; at full price (30 / 150 D) skip.
4. Supply is small: each Vault gift good shows about 4-5% of days (U, simulation in `shop_value.csv`), so planned buying is not possible; act when one appears. Delegate orders (about 120 affinity) add about 33 rating (Special) or 21 (Common); that does not change section 19's Quest Scroll verdict.

**Which partners** (T; `map` = first map, 11-13 are the early ones): Special first: Reina (Flower), Molly (Valuables), Mysterious Merchant (Flower), Naira (Flower), Mateo (Book), Suzu (Valuables), Mio (Book). Which of these you have met is unknown (U); each needs its journal(s) to meet (Reina 3, others 1), and a spare journal is the best gift there is.

## 22. Kingdom shops (all eight): what to buy, in what order, and the coin budget
Data: `data\kingdom_offers.csv` (329 offers), built by `scripts\shop_wiki.py`. Query: `shop_q.py sql "select * from kingdom_offers where kingdom='Cinder Ridge' order by shop_level, priority"`, also tables `kingdom_shops`, `kingdom_coins`, and `shop_q.py rules kingdom`. This replaces the earlier "1,000 coins per Stellatie, about 5 per shop" lines. Labels T / C / M / U.

**Shops** (T; coin amounts and prices do not depend on rank). "Unlock" is where the shopkeeper stands.

| Kingdom (map) | Shop region (rank) | Coin | Shops | Now? |
|---|---|---|---|---|
| Verdantglade (11) | Drasilgard (Apprentice I) | Abundance Leaf | 111-114 | yes |
| Cinder Ridge (12) | Fortburg (Elite I) | Alloy Gear | 121-124 | yes |
| Aqualis (13) | Onsengo (Expert II) | Shimmer Scale | 131-134 | later |
| Loong Haven (14) | Nimbuville (Champion I) | Blade Coin | 141-144 | later |
| Aethyris (17) | Unbroken Camp (Master I), story | Aethyrine Crest | 151-154 | later |
| Harpadia (19) | Harpadia II (Paragon I), story, level 160 | Points | 155-158 | later |
| Ignis (21) | Frostflame City (Saint I) | Frostflame Coin | 159-162 | later |
| Aeperis (23) | region 101 (Ethereal I), story | coin 22, no English name | 163-166 | later |

- Each shop has 4 levels; level 2, 3, 4 need 3,500 / 8,000 / 13,000 (T). **Code-verified (C, `PlayerServiceProxyImpl.SyncShopLevelGroupPurchase`):** every purchase adds shop exp equal to the coins actually paid (after discount) x the level's weight 1; so 1 coin = 1 exp, a 100-coin Stellatie gives 100 exp, and no item gives a bonus. Level 4 is the maximum. Lower levels stay open, stock never resets (T). The NPC has no lock in the data; you must be able to walk there (U).
- Par is 10 coins = 1 D of sticker value (T). Each discount is a one-entry list, so the price is fixed (T; the roll is C).

**Offers, same template in all eight kingdoms** (T; keys, gifts, recipes, ingredients and looks differ by kingdom)

| Level | Offer | Coins each | Copies | Times par | Verdict |
|---|---|---|---|---|---|
| 1 | Stellatie | 100 | 1 | 10x | BUY ALWAYS |
| 1 | Refined Ore x100 | 100 | 1 | 10x | BUY ALWAYS |
| 1 | Stellatie | 600 | 2 | 1.7x | BUY ALWAYS |
| 1 | Refined Ore x100 | 600 | 2 | 1.7x | BUY ALWAYS |
| 2 | Stellatie | 600 | 2 | 1.7x | BUY ALWAYS |
| 2 | Epic Auroral Badge x5 | 450 | 2 | 1.7x | BUY IF coins left after the rows above |
| 3 | Covenite | 500 | 2 | 2x | BUY ALWAYS |
| 3 | Legendary Auroral Badge x2 | 450 | 2 | 2x | BUY ALWAYS |
| 4 | Covenite | 300 | 2 | 3.3x | BUY ALWAYS |
| 4 | Mythic Auroral Badge | 300 | 2 | 3.3x | BUY ALWAYS |
| 1-2 / 4 | Gate key of that kingdom | 1,800 then 3,000 / unlimited | 1+1 per level | | BUY IF a gate blocks a path you want |
| 3-4 | Gateway Key | 3,000 | 1 per level | 1x | BUY IF |
| all | Partner gifts | 300 / 1,500 / 4,500 | unlimited | 1x | BUY IF: filler for shop levels, permanent stats |
| 3+ (map 17) | Abyss weapon or off-hand look (orange) | 2,000 | 1 each | | BUY IF coins spare after gifts: 100 appearance exp (blue gives 40) |
| all | Recipes 600, Lucky Ticket 3,000 | | | 1x | BUY IF you cook / a wheel event is running |
| all | Cooking ingredients, blue looks | | | 1x or less | SKIP |

**Coin budget** (one-time per kingdom; commissions on top)

| Kingdom | Chests | First clears | Seven-day tasks | One-time total |
|---|---|---|---|---|
| Verdantglade | 2,235 | 983-1,352 | 400 | about 3,600-4,000 |
| Cinder Ridge | 2,850 | 1,562-2,081 | 800 | about 5,200-5,700 |
| Aqualis / Loong Haven | | | | 10,200-10,700 / 13,600-14,200 |
| Aethyris to Aeperis | | | | about 11,300-12,000 each |

- Chests S / M / L / XL give 15 / 30 / 60 / 120 (T amounts and placements; U that you open each once). Monsters give 1 (normal), 3 (elite), 10 (boss), 30 (holy beast) on the first stage clear; respawning public mobs give none (T; no respawn of the others is U).
- Commissions: 4 a day (08:00, 12:00, 16:00, 20:00), hold 10 (T text), 150 or 300 coins, mean about 148 per order (T weights). With only maps 11 and 12 open an even split gives about 300 coins a day to each (U). More maps dilute it. A Quest Scroll adds one order.
- Not counted: Verdantglade guide reward 150, linkage event tasks 1,500 per kingdom for maps 11 and 12 (event may not be running, U), events and paid packs.

**Order to spend (maps 11 and 12)**
1. Level 1: the 100-coin Stellatie and Refined Ore, then the 600-coin copies (2,600 in all).
2. Add about 900 to reach 3,500: a gate key you need, otherwise three 300-coin gifts.
3. Level 2: 600-coin Stellatie, then Epic badges (2,100). Fill to 8,000 (about 1,500 more).
4. Level 3: Covenite and Legendary badges (1,900). Fill to 13,000 (about 3,100 more).
5. Level 4: Covenite and Mythic badges at 300 (1,200).
- All discounted offers cost 7,800 coins for about 1,730 D of sticker goods; reaching level 4 and buying them takes about 14,200. Cinder Ridge: chests and clears cover level 2; level 4 needs about 30 more days of commissions at 2 a day. Verdantglade: about 35 days (U, split and exp rule).
- Full clearing of chests matters more than anything else: they are more than half of the one-time coins.

**Keys and gates** (T): Withering Potion (Verdantglade shop) opens 5 gates on map 11 and 3 on map 12; Magic Drill (Cinder Ridge shop) 3 and 5; Water Mine (Aqualis shop) 3 on map 12; Gateway Key (level 3+) 3 and 4. A gate gives 10 map progress; what lies behind it is not traced (U).

**Rank:** the buy and skip list does not change with rank (coins buy nothing else, and sticker prices are fixed). The Rolla-equivalent of a sticker D rises with the rank multiplier, and higher ranks raise the affinity cap for gifts.

**Path to the maximum level (level 4): 13,000 coins paid in each kingdom (C).** Each level's own stock must be enough to reach the next threshold; it is, with filler:

| Step | Stock at that level (coins) | Cumulative paid | Next threshold | Filler needed (par goods) |
|---|---|---|---|---|
| Level 1 | deals 2,600 + key 1,800 + key 3,000 + gifts, recipes, ingredients (unlimited gifts) | 2,600 | 3,500 | 900 |
| Level 2 | deals 2,100 + key 1,800 + 3,000 + Lucky Ticket 3,000 + gifts | 6,500 (with the 900) | 8,000 | 1,500 |
| Level 3 | deals 1,900 + Gateway Key, Lucky Ticket, gifts up to 4,500 | 9,900 | 13,000 | 3,100 |
| Level 4 | deals 1,200 (unlock needs the 13,000 first) | 13,000 then 14,200 | max | none |

So all 6,600 coins of level 1 to 3 deals count toward the 13,000, and 6,400 coins of par goods must fill the rest. Best filler: partner gifts (unlimited, permanent stats), then keys you need. Never take cooking ingredients as filler unless you cook. Time to level 4 with the one-time coins above and about 300 coins a day per kingdom (2 orders each, U split): Cinder Ridge (13,000 - 5,500) about 25 days, Verdantglade (13,000 - 3,800) about 31 days; both together about 29 days if all 4 daily orders go to whichever kingdom you are working on in turn (592 a day). Commission coins arrive only as fast as you finish orders, so finishing every one is what sets the pace.

**Open questions**
1. (Answered, C: 1 coin paid = 1 exp.)
2. How many coins do you hold, and how do your commissions split between the two kingdoms?
3. Do monsters you have cleared come back and drop coins again?
