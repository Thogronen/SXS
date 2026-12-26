# Every resource the planner handles, and where it still guesses (2026-12-25)

Read from `sim_port\rust\src\planner\walk.rs` and `decide.rs`. "Guess" = a fixed habit or hand-set number in place of judging what the choice adds over time. Sources are only listed where they matter to the choice.

| Resource | Spent or used on | How the planner decides today | Guess left in it | State |
|---|---|---|---|---|
| Relic badges | relic pulls by region | worn relics' class fights plus all relics' stats, spent at once | fights and stats added 1:1 (assumed); old fight values; looks only 100 pulls ahead | done |
| Dawnium | shop and merchant offers, recipes, ingredients | best Power per Dawnium; holds money for better offers up to the season end | tested: the holding makes no measurable difference (SC006) | tested |
| Rolla | gear and relic slot levels, general shop, pet food, seasoning | keeps what gear and relic slots will cost up to the next rank; gear or relic level by Power per Rolla | tested: both holds are worth keeping (SC006) | tested |
| Raw and Refined Ore | gear levels | every affordable step; keeps what the next rank needs, nothing for next season | next-rank hold makes no difference | fixed |
| Battle Essence | skill slot levels | every affordable step; keeps what the next rank needs, nothing for next season | next-rank hold makes no difference | fixed |
| Chrono Sand (all kinds) | relic slot levels | level by level while Rolla lasts, against the next gear step | tested: comparison kept (SC006) | tested |
| Mop-up tools | Material Realms | used the day they are held, priced at today's rank | none (SC005) | fixed |
| Stamina | farming, hunt | farms what is shortest; holds before a promotion when farming pays more after | tested: farming by Power per stamina is worse | tested |
| Stellatie | Fantomon pulls | pulled as soon as there are 10 | lot size gives erratic results, cause unknown (SC006) | open |
| Treats | Fantomon levels | fed as they come, none kept for next season | none seen (SC005) | fixed |
| Covenite, class badges | class levels | pulled at once; held once the next class's gate is met | right in the game, but the third class is not modelled so the held ones never pay (SC007) | open |
| Gems | sockets, or sold | sold only if the Dawnium adds more than keeping | tested: comparison kept; which stat to socket is weighted by hand (SC007) | tested |
| Ingredients, dishes, recipes | cooking, or sold | eat or sell by which adds more Power; surplus sold | tested: gathering window makes no difference | tested |
| Destiny Fruit | merchant visits, events | thrown the day it arrives | holding it for events is not modelled (SC007) | not modelled |
| Gifts, affinity items | companions | used on the spot, spread by gain per affinity | no holding choice to test | tested |
| Chests with a choice | the picked line | relics by class fights, others by Power | fallback order for relics without fight values is hand-set | open |
| Gear pieces and shards | melted | always melted | selling shards is not modelled (notes\spend_strategies.md) | not modelled |

## Across all of them
- Value is Power at a goal two seasons ahead (`plan_seasons = 2`). Re-tested: best for Power over time; 3 scores higher each season but ends weaker (SC006).
- Power and every fight use the Mage line, whatever class is set. Needs the unified engine.
- Fixes are scored one at a time with `scorecard`; after each, the earlier ones are scored again, since they feed each other.
