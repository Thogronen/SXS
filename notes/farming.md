# Farming (decoded from client tables, 2026-12-16; user: Elite I = Bronze1, level ~42)

Labels: **[T]** read from a table, **[C]** my reading of client code or table semantics, **[A]** assumed / unverified. Nothing here was checked in game.
`D` = Dawnium, `R` = Rolla. Tables: `TbLegionMap*`, `TbShopGoodsInfo` (shop 20), `TbCookingInfo`, `TbHangUp*`, `TbHomeRandom*`.

## Short answer
- "Farming" in this game is **three guild plots**: Garden (公会种植), Roost (chickens) and Sheepfold (sheep). They cost **no stamina and no Rolla**, only a seed/chick/sheep bought with Guild Token, plus real time.
- They give **Fantomon treats (pet EXP)** and **aptitude materials** (essence / egg / wool). No Dawnium, no stamina, no gear materials.
- Plant only the plot your **main Fantomon** uses (table below).
- The better "home food" source is **cooking Mythic dishes**: each use gives a permanent stat (+1% or more of base). Ingredient nodes are free and capped daily.

## 1. Systems and unlocks
| System (in game) | What it is | Unlock | Costs | Gives |
|---|---|---|---|---|
| Guild Garden / Roost / Sheepfold | shared guild plots, 30 cells at building level 1, up to 129 at level 15 | Guild at Lv 15; buildings appear at Guild Hall 4, level 1 needs Hall 6; Guild Shop level 3 (needs Hall 6) sells the seeds [T] | seed/chick/sheep (Guild Token), 6-12 h | Fantomon treats + essence/egg/wool |
| Cooking (Alchemy Pot) | recipes + ingredients to dishes | home furniture Alchemy Pot, Lv 7, repaired [T] | ingredients; recipes from commissions/shops | heal dishes, temporary buffs, **permanent stats** (Mythic dishes) |
| Ingredient nodes (map "TouchCook") | free pick-ups in the world | reach the map area | none; daily cap 20 / 10 / 5 nodes per type by tier [T] | cooking ingredients |
| Home critters and fallen leaves | tap them at home | home | none | small chests (table below) |
| Cart, Bed, Fruit Tree (idle home) | collect over time | Cart from the start, its pet food at character Lv 45; Fruit Tree Lv 31 [T] | none | Cart: wood/stone 50/h, Rolla 1,000/h, rough stone 100/h, sand 80/h, pet food 10/h; Bed: stamina 5/h and EXP; Fruit Tree: 0.25/h (6/day) Primal Destiny Fruit [T, base rates] |

Plunder (stealing from other guilds' plots) is gated to `AdvanceTest` releases in `TbFunctionLimitInfo`, so probably **not live on US** [T for the gate, A for the server]. The CN/test-only condition also gates rank scaling of treats (`HangUpPetFoodSubRankScaleConditionId` 20114), so **yields do not scale with rank on US** [C/A].

## 2. Guild plots: cost, time, yield
| Level (quality) | Items (garden / sheep / chick) | Time | Cells | Materials (random draws) | Quality odds blue / purple / orange | Treats incl. all interactions (pet EXP) | Guild Token |
|---|---|---|---|---|---|---|---|
| 1 | 410 / 420 / 430 | 6 h | 1 | 6 | 90 / 10 / 0 | 66 (3,300) | 800; some stock at 640 |
| 2 | 411 / 421 / 431 | 9 h | 2 | 12 | 75 / 20 / 5 | 184 (9,200) | 2,400 → 1,680 |
| 3 | 412 / 422 / 432 | 12 h | 3 | 24 | 60 / 30 / 10 | 576 (28,800) | only via T3 chest 6982: 7,000 → 4,200 |

(413/423/433 exist as items but have no growing row yet.) Basic Treats = 50 pet EXP. Interaction events pop up every 30-60 min (2 / 3 / 4 per crop) and give the extra treats; helping pays 1 Affection Token [T/C]. Timers cannot be sped up [T: `CanBoost` 0].

**Value per plant** (materials in blue-equivalents, merging 4 to 1) [T arithmetic]:
| Level | Blue-eq. | per 1,000 tokens | per cell-hour | pet EXP per token |
|---|---|---|---|---|
| 1 | 7.8 | 12.2 (at 640) / 9.8 (800) | 1.3 | 5.2 / 4.1 |
| 2 | 28.2 | 16.8 | 1.6 | 5.5 |
| 3 | 81.6 | 19.4 | 2.3 | 6.9 |

Higher levels are better per token and per cell. Implement (tool) levels are free and unlock with use of that plot: 40 / 160 / 480 / 1,440 plantings give +30/60/90/120% treats and +10/20/30/40% materials [T].

### Which plot for which Fantomon
| Plot (material) | Fantomons |
|---|---|
| Sheepfold (wool 1540-1542) | Falko, Zeioletus, Kels, Yoldra, Mumpkin, Nyxarchon, Hexitty (+ one collab) |
| Roost (egg 1550-1552) | Boaro, Terragon, Armopi, Cabbage Dog, Luminarch Steed, Aegiswing (+ one collab) |
| Garden (essence 1530-1532) | Mandragora, Chomusuke, Sylvaerie, Herbote, Pandarial, Prismora |

[T: `TbPetInfo.AbilityId` and `TbPetAbilityPropInfo` cost lists.] A full aptitude tree costs 5,654 blue + 6,770 purple + 1,020 orange (49,054 blue-eq.), the same for every pet; pages 1 / 2 / 3 are about 570 / 2,450 / 3,540 blue-eq. Farming alone is far too slow for that (page 1 = about 73 level-1 plants), and materials also come from stages, battle pass, events and chests. Treats feed pet level, which counts 14 per level in the season score (`shop_value.md`).

## 3. Guild Token budget and the Guild Shop (weekly)
Income [T]: donation #1 free, #2 20 D, #3 50 D, #4 100 D, #5 200 D, each **300 tokens**; small amounts from guild work and Guild Clash. Free only = 2,100/week; with the 20 D donation = 4,200; with 20 + 50 = 6,300.

| Buy (shop 20) | Price | Needs Shop level | Verdict |
|---|---|---|---|
| Stellatie (110), 3 at level 1 + 3 at level 2 | 500 | 1 / 2 | **first**, up to 6 a week (3,000) |
| T3 Livestock/Seed Chest 6982 | 4,200 (7,000 −40%) | 6 (more at 9, 17) | best farm buy, with surplus |
| Level-1 seed/chick/sheep for your Fantomon | 640 (2 per row), 800 unlimited | 3 | leftover tokens; keeps the plot busy and levels the tool |
| Level-2 | 1,680 | 5 (more at 8, 13, 19) | when you have 1,680 spare and will not reach a T3 chest |
| Rare badge x10 (301) | 400 | 2 | only if badges block a skill |
| Bond Trinket (107) | 400 (800 −50%) | 3+ | optional (Fantomon draw) |

Shop rows are read as adding stock as the shop levels (`UnlockTimeConfig` level), [C]. The goods 30001-30553 are not in shop 20's list and are ignored.

Dawnium per token by donation: #2 = 6.7 D per 100 tokens, #3 = 16.7, #4 = 33, #5 = 67. Stellatie is worth about 20 D per 100 tokens (100 D per 500), so **donate #2 and #3 only, never #4-#5 for farming**.

## 4. Cooking
| Dish type | Effect |
|---|---|
| Recovery (7500-7507) | heal 8% + flat (1,000 at map 11 ... 3,600,000 at map 23). Made from 2 seasonings (8050-8057) + 4 field ingredients; `Count` 50 meaning unverified |
| Blue buff dishes (7550-7553, 7600-7603) | temporary battle buff only |
| **Mythic dishes** (Purple / Orange / Gold) | temporary buff **plus a permanent stat per use** [C: `CalcCookingPropValue`] |

Permanent boost per use of **each dish separately**: uses 1-10 full, 11-30 half, 31-50 20%, 51+ 5% [T: `TbCookingPropEffectFullInfo`]. Full value: Purple +1%, Orange +1.5%, Gold +3% (Truffle Cake, Moonlight Delight +7%) of base ATK, DEF, HP or SPD [T values; the size in the stat panel is **unchecked**, confirm with the first dish].

### Map 11 (Verdantglade) Mythic dishes
| Dish | Stat (per use, first 10) | Needs | Recipe from | Practical? |
|---|---|---|---|---|
| Rounberry Wine 7557 | SPD +1% | 2 Water (1,000 R) + 10 Rounberry | commissions (19% each) | **yes, about 1.4/day from nodes** |
| Kanstein Burger 7555 | DEF +1% | 2 Tender Meat + 10 Sweet Potato | commissions | yes if you have meat |
| Sweet 'n' Sour 7556 | SPD +1% | 2 Tender Meat + 10 Rounberry | commissions | alternative SPD |
| Rounberry Cake 7559 | HP +1.5% | 2 Green Grains + 3 Plump Rounberry + 7 Blue Egg | commissions (12%) or shop 800 D | **yes, about 1/day from nodes** |
| Honeyed Roast 7554 | ATK +1% | 2 Tender Meat + 10 Honey | commissions | only from honey you get free |
| Sunshine Scramble 7558 | HP +1.5% | 2 Grains + 7 Multiflora Honey + 3 Egg | commissions or 800 D | honey-limited |
| Royal Meat Pizza 7560 | ATK +3% | 1 Exquisite Meat + 4 Cobalt Egg + 6 White Truffle | shop 2,400 D | later; egg/truffle 135 D each |
| Truffle Cake 7561 | ATK +7% | 1 Exquisite Meat + 2 Grains + 4 Royal Jelly + 16 Truffle | shop 4,800 D | very expensive; a later goal |

Map 12 dishes (7604-7611: Fruit-Glazed Stew ATK, Tagine / Roast Chestnut / Toasted Nut DEF, Solar Halo / Curry Feast SPD, Dance / Moonlight HP) are **separate** counters, so each new map adds another first-10 round. [T]

**Ingredient nodes per day** (map 11, expected from rules 210-212, 70% plain / 30% better) [T]:
| Node type | Daily cap | Expected |
|---|---|---|
| Potato | 20 nodes | 56 Potato, 12 Sweet Potato |
| Rounberry | 10 | 14 Rounberry, 3 Plump |
| Bird egg | 5 | 7 Blue, 1.5 Cobalt |

Respawn and reachability of nodes are server side [A]. Meat: Raw Meat drops from monster stages 5006/5208 at 30% x split; 3 Raw = 1 Tender, 3 Tender = 1 Prime, 3 Prime = 1 Exquisite [T].

### Shop items for cooking
| Item | General shop price (R, unlimited) | Sold from map | Use |
|---|---|---|---|
| 8050 Water | 500 | 11 | Rounberry Wine, riceball, Wonder dishes |
| 8051 Pepper | 1,000 | 12 | heal dish, map-12 recipes |
| 8052 Sugar / 8053 Salt | 1,500 / 2,250 | 13 / 14 | heal dishes |
| 8054 Woodfruit / 8055 Milk | 4,000 / 9,000 | 17 / 19 | later |
| 8056 Cream / 8057 Cheese | 9,000 / 9,000 | 21 / 23 | later |

Flat Rolla prices, no discounts, so they get cheaper in stamina terms each promotion (804 R per stamina at Elite I; Water = 0.6 stamina). Verdantglade kingdom shop sells ingredients for kingdom coins (Honey 150, Rounberry 150, eggs 450, White Truffle 1,350; lifetime stock) — spend coins on Stellatie/badges first (S027).

## 5. Home critters and leaves (small, free)
| Chest | Contents (one of) | Refresh |
|---|---|---|
| Fallen Leaf 6013 | Destiny Fruit x1, Wood x50, Stone x50 | 16-18 h, up to 6 |
| Random Manor Pet 6015 | Legendary Skill Shard x3, Essence x3, Wool x3, Egg x3, Basic Treats x10 | 8-9 h, up to 9 |
| Random Manor Pet 6017 | Mythic/Legendary Relic Shard, Refined Ore x20, Stone x100, Sand x80 | same |

[T for contents/timers; how many spawn for you is server side.] Home visit (Lv 38) and its Dawnium shop: `shop_value.md` S019.

## 6. What it feeds
| Output | Progression |
|---|---|
| Treats | pet level → pet stats (merged into yours, weak per point) and season score 14/level |
| Essence / egg / wool | Fantomon aptitude nodes → rating and pet stats |
| Permanent dishes | your base ATK/DEF/HP/SPD, so rating |
| Critter chests | skill / relic shards, pet materials, wood/stone for Cart |
| Affinity | **nothing**: dishes and crops are not NPC gifts (`TbNpcGiftInfo` has none) |

## 7. Routine
| When | Do |
|---|---|
| Every visit | collect Cart; tap home critters and leaves |
| Daily | pick the ingredient nodes (egg 5, Rounberry 10 first); cook and eat every Mythic dish you can while it is within its first 10-30 uses; 20 D guild donation; 50 D only if short for Stellatie |
| Daily if you farm | plant before a long break (L1 6 h, L2 9 h, L3 12 h), one morning and one evening; do interaction events when they appear; collect |
| Weekly | Guild Shop: 6 Stellatie, then T3 chest, then seeds for your main Fantomon |

## Buy when (same style as `shop_buy_guide.md`)
| Buy | Where / price | When it is worth it | Changes with progress |
|---|---|---|---|
| Stellatie | Guild 500 tokens, 6/week | always first | stock at shop level 2 doubles |
| T3 farm chest (6982) | Guild 4,200 | after Stellatie, when tokens are spare and plot has 3 cells | best value; extra stock at shop 9, 17 |
| L1 seed / chick / sheep (your pet's) | Guild 640 (then 800) | spare tokens; to reach 40 plantings for tool level 2 | tool levels raise yield |
| L2 seed / chick / sheep | Guild 1,680 | spare tokens and no T3 chest access | |
| Water | General 500 R | 2 per Rounberry Wine | cheaper in stamina each rank |
| Other seasonings 8051-8057 | General | only for a recipe you are cooking | |
| Recipe: Rounberry Cake / Sunshine | Vault/merchant 800 D | only if commissions have not given it and you have the eggs | |
| Recipe: Royal Pizza / Truffle Cake | 2,400 / 4,800 D | not now | |
| Guild donation #2 (20 D) / #3 (50 D) | Dawnium | 20 always; 50 if short of tokens for Stellatie | |
| Guild donation #4-#5 | 100-200 D | never for farming | |
| Ingredient shop buys (kingdom coins) | 150-1,350 coins | only surplus coins after Stellatie | |

## Open (check in game)
1. Is your guild at Hall 6 / Shop 3, and are the plots built? Which shop level?
2. After the first Mythic dish, does the stat go up by the stated % of base?
3. Are nodes and critter spawn rates as listed? Is plunder visible anywhere (table says test-only)?
4. Is the 30-cell plot shared by all members (read so from "can't move another player's chicks") or per member?

## How much it helps (added 2026-12-16)
Sticker values from `TbItemInfo.Price`: Basic Treats 100 R, blue material 10 D. They are list prices, not Dawnium you can earn. Base yields (no tool bonus), Elite I: 804 R = 1 stamina.
| Plant | Tokens | Materials | Treats as Rolla (stamina) |
|---|---|---|---|
| L1 | 640 | 7.8 blue-eq. (78 D) | 6,600 R (8) |
| L2 | 1,680 | 28 (282 D) | 18,400 R (23) |
| L3 | 4,200 | 82 (816 D) | 57,600 R (72) |

Weekly, with the 20 D donation (4,200 tokens): 6 Stellatie takes 3,000, leaving about 2 L1 plants = 16 blue-eq. + 132 treats. Skipping Stellatie for one L3 = 82 blue-eq. + 576 treats. For scale: the Cart makes about 240 treats a day from character Lv 45 (base rate), and aptitude page 1 needs about 570 blue-eq. No stamina, Rolla, gear or relic materials come out of the plots.

## Aptitude materials: source comparison (added 2026-12-16)
Blue-equivalents of YOUR Fantomon's material (4 blue = 1 purple, upgrade only).
| Source | Yield | Per 1,000 Guild Tokens |
|---|---|---|
| T3 farm chest 6982 (4,200) | 82 per plant | 19.4 |
| L2 seed (1,680) | 28 | 16.8 |
| L1 seed (640 / 800) | 7.8 | 12.2 / 9.8 |
| Bond Trinket (400) into Fantomon chest 6003 | about 0.7 (also shards) | 1.8 |
| Random Manor Pet 6015 (free) | about 0.6 per critter | - |
| Selection chests 6950 / 6951 / 6952 (event shops, events) | 20 blue / 10 purple / 3 orange, your choice of type | - |

[T: `TbChestInfo`, rules 20400/20401, random pools 53323/53324] Farm is far better than Trinkets for aptitude. In selection chests take blue until purple blocks a node (page 1 needs 418 blue, 38 purple). Trading all 6 weekly Stellatie (3,000 tokens) for L1 seeds buys about 37 blue-eq. more per week.
