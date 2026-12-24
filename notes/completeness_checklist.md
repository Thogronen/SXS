# Planner completeness checklist (started 2026-12-23)

Goal: every table that gives or takes something is either in the planner or left out on purpose, and no number in the planner is typed in when the game data has it.

**Done for an item means:** read from the table by the export script, planner parity still 93/93, the "assumption" line removed or reworded, and a PL fact added. Mark `[x]` then.

## 0. Foundation
- [x] Switch `data\sxs.db` to game data 173 (done 2026-12-23; backup in `data\backup`; updates now run with `scripts\update_game.py`, PL042)
- [x] Write the code-decryption step into `notes\patch_update_procedure.md`
- [x] Try again on the 10 tables not read fresh (all 636 read)
- [x] Coverage check and resource web rerun on the new database

## 1. Missing altogether
- [ ] Talking to characters: one-off rewards (`TbNpcDialogueInfo`), with region and whether reachable
- [ ] Relic blessing: a sink for Rolla, Rare and Epic Chrono Sand (`TbTreasureBlessInfo`)
- [ ] Partner friendship rewards, including mop-up tools
- [ ] Partner adventures (`TbNpcAdventureTravelInfo`)
- [ ] Arena daily award and Arena Tokens (`TbArenaDailyAwardInfo`)
- [ ] Gems: income, merging, sockets and the Power they add
- [ ] Daily dungeon: entry limit, rooms, rating rewards
- [ ] Cooking and ingredient nodes (dishes are a flat guess now)

## 2. Typed in, although a table should have it
- [x] Material Realm payouts per tool: main resource from measured hits, side resources one table swing (PL049)
- [x] Daily tasks: rewards and the level or region they open (`TbTaskInfo`) (PL046; also found 3 Stellatie and 40 Rare badges a day missing)
- [ ] Guild: daily tokens, weekly shop picks and prices (`TbLegionDonateInfo`, `TbShopGoodsInfo`)
- [ ] Arena weekly shop (`TbShopGoodsInfo`)
- [x] General shop packs and pet food price (PL051)
- [x] Buy materials from the general shop when upgrades lack them (PL054)
- [x] Every Dawnium offer in the tables, chosen by Power gained (PL056)
- [x] Island and Guild shops chosen by Power gained (PL058)
- [ ] Arena and event shops (no income figure for their currency yet)
- [x] Event rewards from the tables (PL057)
- [ ] Use what piles up: gems, Bond Trinkets, gifts, skill shards (PL055)
- [ ] Vault and merchant offer prices (Vault odds and prices already read; merchant still to check)
- [ ] Events: day 7 and 14 lumps and the repeating events (activity tables and their schedule)
- [ ] Gear melted per day: the per-piece return is in `TbItemInfo`; pieces per day is a guess
- [ ] Daily dungeon extra yields
- [ ] Dish stat bonus per use (`TbCookingInfo` and related)

## 3. Not in the tables: needs a look in game
- [ ] EXP per map object (three measured points now)
- [ ] Stamina tap yields (formula matches what was measured; recheck at a new rank)
- [ ] Material Realm: what one hammer pays on a Refined Ore Mine (table 5; PL049)
- [ ] Refined Ore map node: does it exist? (planner counts it)
- [ ] Fight model accuracy (win or lose is uncalibrated)
- [ ] Planner Power against in-game Power
- [ ] Sellers: do gems and ingredients actually sell?

## 4. Your choices: should be settings, not fixed
- [ ] Hours played per day
- [ ] Dawnium kept back for season end (1,000 now)
- [ ] Which classes (Mage then Sorcerer now)
- [ ] Monthly Pass on or off (already a setting on the site card)

## 5. Keeping it complete
- [ ] Go through every line of `notes\coverage_audit.md` once and mark it: add, or leave out with a reason
- [ ] Put the leave-out list into `scripts\coverage_audit.py`, so a rerun shows only new tables
- [ ] Make the audit check where each resource is spent and earned by amount, not only by table name
- [ ] Run it after every game update
- [ ] Compare one real day of play with the planner's day

Suggested order: 0, then 2 (errors already inside the plan), then 1, with 3 whenever you are in the game.
