# How damage works (plain version)

Worked out from the game's code and checked against real hits and Battle Test totals. Not an official formula.

**One hit = skill power × armor × element × bonuses × level gap, then luck.**

1. **Skill power:** your ATK times the skill's percentage, plus a small fixed amount that grows with skill level and rank.
2. **Armor:** you keep ATK ÷ (ATK + enemy DEF). If your ATK equals their DEF, half gets through. If your ATK is twice their DEF, two thirds gets through.
3. **Element:** affinity for that element and Elemental Mastery add damage. The enemy's resistances take some back.
4. **Bonuses:** DMG Boost raises it. The enemy's DMG RES lowers it.
5. **Level gap:** against monsters, each level you are above them adds about 4%. Being below them hurts.
6. **Luck:** a crit multiplies the hit (at least 1.3 times). A block reduces it.

**Turns: how often you hit** (speed changes this, not the size of a hit)

**Your turns = rounds × √SPD ÷ 50**, rounded down.

- In the 10-round Battle Test, 3,690 speed gives 12 turns. A 13th needs about 4,225 and a 14th about 4,900.
- A skill with a 1-turn cooldown is used on every second turn, starting with your second. So 12 turns is 6 casts, and the 7th needs the 14th turn.
- Speed pays less the more you have: double the speed is only about 40% more turns.
- The turn length comes from the game's code. The round length (2,000) is our estimate from what you see in the Battle Test.

**Total damage = damage per cast × number of casts.**

**Survival** is the same formula pointed at you, and then: how many of their hits can your HP take before you have killed them?

**What to raise**
- Levels first, when you can.
- ATK: it counts twice (skill power and armor).
- Then Mastery and the affinity of the element you actually use.
- DEF and HP together keep you alive.
