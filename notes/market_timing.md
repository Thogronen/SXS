# Trading Post: taxes and timing (2026-12-23)

Table values unless marked. Nothing here is checked in game.

## Taxes (`TbTradeTaxRateInfo`)
| Sale income in Dawnium | Trading Post | Auction House |
|---|---|---|
| up to 5,000 | 10% (5%) | 10% (5%) |
| 5,001 to 20,000 | 20% (12%) | 20% (12%) |
| 20,001 to 100,000 | 30% (20%) | 30% (20%) |
| 100,001 to 200,000 | 50% (40%) | 30% (20%) |
| over 200,000 | 70% (60%) | 30% (20%) |

In brackets: with the Membership Badge (item 330; the link to the tax rate is assumed). No listing fee was found. The bracket follows your sales income of the current month, separately for the Trading Post and the Auction House (client code, facts AU005).

## When to sell
- **Gear shards are rank-locked:** you can only trade shards of your current rank's gear. Sell spare ones before you promote; a listing left over is returned.
- **New rank or island:** more players want the old-rank shards before they promote and the new ones right after (guess, not data).
- **Prices move up to 10% a day** inside the item's band. Sell in the top third, buy in the bottom third.
- **Dishes and appearance boxes have a fixed price:** timing does not matter.

Helper: `cargo run --release --bin market -- <server day> "Silver Egg=170"` lists the days more goods open and says sell, wait or buy.

## Gear and melting
- White to Orange gear melts into Raw Ore; Purple also gives 5 Refined Ore, Orange 10. It does not give shards.
- Mythic and Divine gear melt into 20 or 50 set shards (`notes/gear_supply.md`).
- Only the 657 set pieces made from 100 shards can go to the Auction House.
