# Auction House & Trading Post — Worth It or Not?

A plain-English buyer/seller guide built from Sword x Staff game tables (`TbTradingPostItemInfo`, `TbAuctionGoodsInfo`, `TbEquipPieceMergeInfo`, `TbEquipInfo`, `TbTradeTaxRateInfo`, `TbCookingInfo`).  
Marks: **`T`** = table-verified · **`M`** = player-measured · **`A`** = heuristic / depends on server market demand.

---

## 1. Four Golden Rules
1. **Auction timer is 5 hours flat (`M`):** Bids do **not** refresh the timer—check back every 5 hours.
2. **One-way currency (`T`):** Buyers pay **Luminium** for auction gear, auction recipes, cooked dishes, and appearance boxes. Sellers always receive **Dawnium** (minus tax).
3. **1:1 baseline (`M`):** Because you can always convert Luminium → Dawnium at **1:1**, never spend Luminium on anything that returns less than `1×` Dawnium (unless you are buying permanent power or an unlock you specifically want).
4. **Tax brackets (`T`):** `10%` up to `5,000` Dawnium · `20%` up to `20,000` · `30%` above (`5%/12%/20%` with privilege item `330`). Shard trading is **rank-locked** (`RankLimitOp = "="`)—sell before promoting out of an era.

---

## 2. Gear Shards (`Trading Post`)
- **Mythic (`Gold`) shards:** Standard `250/10` · **Ceiling `300/10`** (`2,700` D net per `100` shards) · Floor `10/10` (`T`).
- **Divine (`Red`) shards:** Standard `400/10` · **Ceiling `500/10`** (`4,500` D net per `100` shards) · Floor `10/10` (`T`).
- **Worth it when (`A`):**
  - **Sell at ceiling** if you already have the piece, it's off-class/weak, or you're about to move to the next era.
  - **Keep & merge (`100` shards)** when it's a meaningful upgrade early/mid in a long era (`Expert` 35d, `Champion` 67d, `Master+` 101d) or needed to clear the next dungeon gate.
  - **Never** merge `100` shards *just* to auction a random piece unless bids reliably beat `10 × shard_price`.

---

## 3. Auction Gear (`657` pieces — all are `100`-shard merges)

### A. Buying Junk Gear to Recycle (Luminium → Dawnium)
Recycling any gear piece returns **`20` shards** (`T`). That beats converting Luminium → Dawnium **1:1** whenever:

$$\text{bid} < 1.8 \times \text{shard\_price\_per\_10} \quad (\text{at } 10\% \text{ tax; } 1.6\times \text{ at } 20\%)$$

| Shard Price (per 10) | Net Dawnium from `20` Shards | Max Bid to Beat 1:1 |
|---|---|---|
| `< 56` | `< 100` D | **Skip** (convert 1:1 instead) |
| `100` | `180` D | **`180` Lum** |
| `250` *(Mythic std)* | `450` D | **`450` Lum** |
| `300` *(Mythic cap)* | `540` D | **`540` Lum** |
| `400` *(Divine std)* | `720` D | **`720` Lum** |
| `500` *(Divine cap)* | `900` D | **`900` Lum** |

### B. Buying Good Rolls to Wear
From `TbEquipInfo.AttributeTypeWeights` (`sum = 1,000`, `T`):

| Roll Type | Mythic | Divine | Self-Craft EV (80 net shards/try) |
|---|---|---|---|
| **`Normal`** | `95.5%` | `95.0%` | 1 try (`2,400` / `4,000` D) — **don't overpay** |
| **`MultipleProp`** | `2.2%` | `2.4%` | `~109k` / `~167k` D |
| **`SpecialProp`** | `1.6%` | `1.8%` | `~150k` / `~222k` D |
| **`PassiveSkill`** | `0.7%` | `0.8%` | `~343k` / `~500k` D |

- **Verdict:** Paying `4k–9k` Luminium for a genuine **`MultipleProp` / `SpecialProp` / `PassiveSkill`** upgrade is a **massive bargain** compared to gambling shards yourself. Paying `4k+` for a `Normal` roll is usually a bad deal.

### C. Selling Unwanted Drops
- **Floor:** Never list below the **`20`-shard recycle floor** (`~600` Mythic / `~1,000` Divine at ceiling shard prices). Recycle if bids stay below it.

---

## 4. Auction Cooking Recipes (`63` items)

| Tier | Shop / Free Source (`T`) | Auction Verdict |
|---|---|---|
| **Blue / lower** (`31`) | `600` region currency | **Skip** (easy to buy with region currency) |
| **Purple** (`31`) | **Commissions only** (`18.75%`–`25%`) — cheapest `+1%` base stats | Not in Auction House; grind commissions |
| **Orange** (`16`) | **`800` D** Mysterious Merchant · **`12.5%`** commission drop | **Skip near/above `800`.** Below `500` only if you want it *now* — remember `500` Lum can flip via junk gear into `~2,700` D |
| **Gold (`1st` / `2nd`)** (`16`) | **`2,400` / `4,800` D** Mysterious Merchant (no free drop) | **Worth bidding** well below shop price if you plan to eat/cook it |

*(Payback selling dishes with bought ingredients at standard price: `9` dishes at shop price; `~6` dishes at `500` for an Orange recipe. Free-gathered ingredients recover `540` D net per `600`-D dish.)*

---

## 5. Trading Post: Dishes, Ingredients & Gift Boxes
- **Cooked Dishes (`32` Orange/Gold, `T`):** Permanent base stat dishes decay **per dish** (`1–10 = 100%`, `11–30 = 50%`, `31–50 = 20%`, `51+ = 5%`). **Eat first `10` uses** for your main stats; sell only surplus near the top of the `200–1,800` band (cooking wins over raw ingredients above `~450` D/dish).
- **Raw Ingredients (`81`, `T`):** Band `15–65` (standard `45`). Buy a missing ingredient at/below sticker; don't dump raw ingredients near the bottom (`15`) when cooking captures up to `3×` standard.
- **Appearance Gift Boxes (`69`, `T`):** Standard `300` Lum → `270` D net (`0.9×`). **Never buy for Dawnium**; sell unneeded drops.
- **Gems (`48`) & Pet Ability Food (`9`):** Flagged `IsObsolete` (`T`) — **always skip**.

---

## 6. Full Reference Table
All **330** non-obsolete Trading Post items + Auction House recipes with bands, net payouts, `1:1` break-even bids, alternatives, and plain-English verdicts:
- CSV: `data/market_guide_table.csv` (rebuilt by `python scripts/export_market_guide_table.py`)
- SQLite: `decoded_market_guide_table` in `data/sxs.db`
