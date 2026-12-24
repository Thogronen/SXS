# Region and kingdom shop strategy (Mage, level 44-45)

Built 2026-12-20 on `notes\shop_value.md` sections 13-22, `notes\shop_buy_guide.md`, `data\kingdom_offers.csv` (329 offers; `python scripts\shop_q.py sql "select * from kingdom_offers where kingdom='Cinder Ridge'"`). Labels: **T** table-verified, **C** code-verified, **M** user-measured, **A** assumed/unverified, **S** server-side.
Class does not change any price or stock (T: shop tables have no class column), so "Mage" only matters through what you spend the goods on (Stellatie for skills, Refined Ore for gear, badges for the Goddess/relic track). Your rank is about Elite I (A: from level 44-45; Cinder Ridge opens at level 40, T unlocks.md).

## 1. Two kinds of shop (do not mix them up)
| Shop | Currency | Reset | Where this note covers it |
|---|---|---|---|
| Kingdom shops (8), 4 levels each | the kingdom's coin | **never resets**, stock is lifetime (T, RefreshCycleType None) | sections 2-4 |
| Rolla / Dawnium shops by rank (Vault, Rolla shop, guild, arena) | Rolla, Dawnium, tokens | daily / weekly (T) | `shop_buy_guide.md` (use that table as is); rank table `shop_q.py ranks "Elite I"` |

## 2. Which kingdom shops you can use now
| Kingdom (map) | Coin | Open to you at 44-45? | Why |
|---|---|---|---|
| Verdantglade (11) | Abundance Leaf | **yes** | shopkeeper Drasilgard, Apprentice I (T) |
| Cinder Ridge (12) | Alloy Gear | **yes** | Fortburg, Elite I (T) |
| Aqualis (13) | Shimmer Scale | later (Expert II) | needs the Expert rank to reach |
| Loong Haven (14) | Blade Coin | later (Champion I) | |
| Aethyris, Harpadia, Ignis, Aeperis | Aethyrine Crest, Points, Frostflame Coin, a coin with no English name | later (Master I to Ethereal I; some story-gated) | |
Coins of a locked kingdom come only from that kingdom (and its commissions), so **concentrate on maps 11 and 12 and ignore the other six** until you have the rank.

## 3. What every kingdom sells (same template, T) and the verdict
| Level (needs coins spent) | Offer | Coins | Copies | Verdict |
|---|---|---|---|---|
| 1 (0) | Stellatie | 100 | 1 | **BUY ALWAYS** (10x par) |
| 1 | Refined Ore x100 | 100 | 1 | **BUY ALWAYS** (10x par) |
| 1 | Stellatie, Refined Ore x100 | 600 each | 2 each | BUY ALWAYS (1.7x) |
| 2 (3,500) | Stellatie | 600 | 2 | BUY ALWAYS |
| 2 | Epic Auroral Badge x5 | 450 | 2 | BUY IF coins remain |
| 3 (8,000) | Covenite | 500 | 2 | BUY ALWAYS (2x) |
| 3 | Legendary Auroral Badge x2 | 450 | 2 | BUY ALWAYS |
| 4 (13,000) | Covenite | 300 | 2 | BUY ALWAYS (3.3x) |
| 4 | Mythic Auroral Badge | 300 | 2 | BUY ALWAYS |
| all | Partner gifts 300 / 1,500 / 4,500 | | unlimited | BUY IF: filler, par 1x, permanent affinity |
| all | Gate keys (1,800 / 3,000), Gateway Key 3,000 | | 1 each | BUY IF a gate blocks something you want |
| all | Recipes 600, Lucky Ticket 3,000 | | 1 | BUY IF you cook / a wheel event runs |
| all | Cooking ingredients, blue looks (2,000) | | | **SKIP** (below par) |
Shop level, not time, unlocks: each coin paid adds one point of shop level (C, `SyncShopLevelGroupPurchase`); the level counts the discounted price. Shop level 4 is the cap. Everything BUY ALWAYS costs 7,800 coins per kingdom; getting to level 4 needs about 14,200 coins, so ~6,400 of those coins are par-value filler (gifts or keys you want).

## 4. What differs per kingdom (T)
| Kingdom | Gate keys sold | Partner gifts (coins) |
|---|---|---|
| Verdantglade | Withering Potion (1,800 then 3,000), Gateway Key | Iris, Jungle Fables 300; Mandrake 1,500; Crimson Rose 4,500 |
| Cinder Ridge | Magic Drill, Gateway Key | Silver Goblet 300; Golden Ingot, Blazing Legends 1,500; Glittering Diamond 4,500 |
| Aqualis | Water Mine, Gateway Key | Teacup 300; Silken Dreams 1,500; Goddess Chronicles, Jade Mirage 4,500 |
| Loong Haven | Cloud Jade, Gateway Key | Rolla Management Made Easy 300; Flavors of Kanstein, Luminous Jade 1,500; Path to Immortality 4,500 |
| Aethyris | Purifying Hammer, Gateway Key | Golden Leaf 300; Feather Quill 1,500; Golden Crown 4,500 |
| Harpadia | Brick Switch, Gateway Key | Towel 300; Sakura 1,500; Fine Pocket Watch 4,500 |
| Ignis | Flame Hammer, Frost Hammer, Gateway Key | Silver Goblet 300; Golden Ingot 1,500; Path to Immortality 4,500 |
| Aeperis | gate keys 317, 318, Gateway Key | Jungle Fables 300; Blazing Legends 1,500; Goddess Chronicles 4,500 |
Gift preference by partner kind is in `affinity_partners.csv`; a gift is worth buying only if it matches a partner you want to level (shop_value.md section 21: gifts are below tool packs and the Stellatie routes, so use them only as filler).
Aethyris (map 17) shop level 3 and up also sells Abyss weapon and off-hand looks (2,000 coins, orange gives 100 appearance exp, blue 40); each appearance level is +1% to one stat (T, S031). Only with coins spare; later.

## 5. Order to spend, for you (maps 11 and 12 only)
1. Level 1 in both kingdoms: the 100-coin Stellatie and Refined Ore x100, then the 600-coin copies. (2,600 coins each.)
2. Reach 3,500 with a gate key you need, otherwise three 300-coin gifts (a gift for Karlos, Hui or Chief-type Common partners that are low level; preferred category).
3. Level 2: 600-coin Stellatie (2), then Epic badges if coins remain; fill to 8,000.
4. Level 3: Covenite (2) and Legendary badges (2), fill to 13,000.
5. Level 4: Covenite and Mythic badges at 300.
6. **Which kingdom first?** Cinder Ridge: its one-time coins are higher (about 5,200-5,700 vs 3,600-4,000, A placements), so it reaches level 2 on chests and first clears alone; put the commission coins and your spending in whichever kingdom is closer to the next boundary. Both give identical goods, so only the boundary matters.

## 6. Coin income and time to finish (A on reachability, S on the split)
- One-time: Verdantglade about 3,600-4,000, Cinder Ridge about 5,200-5,700 (T placements; that you open every chest is A).
- Commissions add about 150 coins per order, 4 a day (about 600 a day in total, S: split over open regions). With two kingdoms open an even split is about 300 a day each (A). See `commissions.md`.
- So level 4 (about 14,200 coins) is roughly 35 days in Verdantglade and about 30 in Cinder Ridge after the one-time coins (A, from shop_value.md section 22). Level 3's Covenite pair is reachable far sooner (about 12 days).

## 7. What a Mage buys and skips, in short
- **Buy (always):** all Stellatie (skill ranking is the Mage's main upgrade path), Refined Ore x100 (equipment), Covenite (prayer after promotion), Legendary and Mythic Auroral Badges (rolled into the Goddess card track).
- **Buy if:** Epic badges once the above are done; gate keys only for areas you want to open (check the key's target before buying); Lucky Ticket only when a wheel event is running; recipes only if you will cook (Mythic dishes give permanent stats, farming.md).
- **Skip:** all cooking ingredients (50-1,350 coins for 1x par or worse), blue and orange looks except the appearance-exp case above, any gift above your preferred category.
- Rolla and Dawnium shops by rank: follow `shop_buy_guide.md` unchanged. The coin shop does not compete with them: coins can only be spent here.

## 8. Not verified / server-side
- Your actual rank, shop levels and current coin holdings (not in tables). Tell me the coins in each kingdom and I will tell you the exact next purchases.
- Whether every chest and first-clear coin is still collectable (A), and the real commission split between kingdoms (S).
- Market value of Stellatie, badges and Covenite is derived from Dawnium sticker prices (A), not an in-game market.

## 9. Queryable (state as input)
Tables `kingdom_offers`, `kingdom_shops`, `kingdom_coins` (copied from the shop wiki) and the input table `player_state` (is_open, coins_spent, coins_held per kingdom). Views: `shop_level_now` (level and coins to next level), `shop_next_buys` (BUY offers in order, status open/needs N coins, affordable), `commission_daily`, `commission_target_days`. Example: `python scripts\q.py sql "select * from shop_next_buys where kingdom='Cinder Ridge'" --limit 20`. Set state with SQL on `player_state`, then `python scripts\strategy_tables.py --save-state`. Built by `scripts\strategy_tables.py` (called from `build_db.py`; the copy needs `data\shop_wiki.db`, built by `shop_wiki.py`).
