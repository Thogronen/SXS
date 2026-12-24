# Pet planner: profile section and how the site takes it

Engine: `web\pet\plan.js` (pure: `weeklyIncome(P, E)`, `makePlan(P, E, pets)`; no DOM). Data: `data\pet_bundle.json` (rebuilt by `python scripts\pet_page.py`; model scores from `scripts\pet_model.py`). Page: `notes\pet_app.html` (stand-alone, same file shape as the relic page).

## Profile section `pets` (browser key `sxs_profile_pets_v1` today; the site profile should hold it under `profile.pets`)
```
level 50, fruit2 false            (Fruit Tree 2 built: opens chest + crystal shop with level 50)
arenaRank, fightsPerDay, winPct, defenceWins
donations 1-5, guildTrinkets (a week), vault (bool), useUniversal (bool)
stock { tokens (Arena), guildTokens, crystals, trinkets, dawnium, kelsShards }, guildShopLevel, guildReserve
owned [pet names]   goals [pet names in order]
```
Class lives in the shared profile (`class`), not here: scores are looked up by class in `bundle.model.by_class[class].res[pet] = [killSpeed%, survival%, score]`.

## What the site must supply
Player level, class, rank, owned pets, holdings. The pet page asks for them itself today; with the shared profile they are pre-filled and the questions disappear. Screenshot import (later): pet screen -> owned + level; shop screens -> holdings.

## Still hard-coded / assumed (all flagged in the page)
Shops restock weekly; Universal Legendary shards merge into Kels; skill-colour shard cost charged once; chest odds as shown in game; scores exist only for Elite I (other regions show caps). Later regions need the relic page's stat scaling.

## Shops (PT028)
One wallet per currency; each shop only takes its own: Arena Token -> Arena shop, Guild Token -> Guild shop, Dawnium -> Vault shop and donations, Summon Crystal -> Pet shop. The engine reads `bundle.econ.shops`; the site's Resources page can reuse the same table for every currency.

## Potential (PT033)
Profile `pets` gains `pot {pet: level 0-40}`, `shards {pet: spare shards}`, `slot {pet: "main"|"sub"}`; `fruit2` now defaults true. Engine: `potentialAdvice(P, PO, subScore, pets, E)` in `web\pet\plan.js`, with `PO = model.by_class[class].invest.potential[Purple|Orange|Gold]` = {cost, value, score by slot share 1.0/0.5 at levels 0,5,10,20,30,40} written by `scripts\pet_model.py`.

## Aptitude and Potential (PT034; replaces the PT033 lines above)
Profile `pets` keys: `slot {pet: main|sub}`, `apt {pet: blue-wool equivalents spent, 0-3018}`, `colour {pet: Purple|Orange|Gold|Red|Rainbow reached}`, `pot {pet: activated Potential level}`, `shards {pet: shards on hand}`. Engine `potentialAdvice(P, PO, subScore, pets, E, AP, SK)` in `web\pet\plan.js`; AP = by_class[class].invest.aptitude[Purple|Orange|Gold] {total, score[slot 1.0|0.5][potential 0|20|40][blue-eq]}, SK = model.skill[Epic|Legendary|Mythic][colour] (shards from the pet's own colour), PO = invest.potential (thresholds), all written by `scripts\pet_model.py`. Screenshot import later: skill colour and aptitude node levels from the pet screen.

## 2026-12-18
pet_model.json by_class.<cls>.invest gains aptitude_type {Attacker|Tank|Assistance: {Purple|Orange|Gold: {total, score}}} (aptitude = Tank, kept), apt_plan {type: {quality: [[node, from, to, cumulative cost, score]]}}; top level apt_nodes {ability: {node: [stat, page, [prev]]}} and apt_material {ability: [item ids]}. Pet rows carry abil (TbPetInfo.AbilityId); regions carry classes {line: in-game name}. No new profile keys (view state 'fpet' is not saved).

## Additions (2026-12-18)
by_region[island][class]: `res[pet][colour]` = [kill %, survive %, score]; `res_lv[level][pet][colour]` same at other skill levels; `skill_level` (= region pet level, max 100); `sub[pet]`; `lineup[0..5][0..3]` (0 = pets as obtained, 1..5 = at least Epic..Chroma colour; n subs); `invest` {share_cap, potential, aptitude_type}. Aegiswing is scored with its crit/accuracy buff.
