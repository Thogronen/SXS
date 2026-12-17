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
