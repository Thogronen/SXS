"""Written lines per pet: two short card lines, why it is good, where it falls short. Source: the skill's own text (pet_bundle.json); no figures that are not in it."""
W = {
 'Falko': ('Physical hit', 'Small area', 'Every time you attack, it adds a hit on your target and anyone right next to it.', 'The hit is small, so a Legendary pet in the same spot does more.'),
 'Boaro': ('Shield as you lose HP', 'Up to 5 times', 'It gives you a shield every time you lose 15% of your HP, up to 5 times a battle. More DEF makes the shields bigger.', 'It deals no damage of its own, so it does little where only damage counts.'),
 'Mandragora': ('Heals an ally', 'When you cast on one', 'It heals an ally when you use a Technique on one. It is made for teams, which are not rated here yet.', 'When you fight alone the skill has no one to heal, so you only get its stats.'),
 'Zeioletus': ('Light hit, small area', 'Lifts enemies', 'It adds a Light hit on a small group, up to twice every 2 turns. Large enemies take 20% more from it.', 'The skill does nothing to keep you alive.'),
 'Terragon': ('Physical hit, one target', 'May cut ATK by 25%', 'It adds a hit once a turn, with a chance to cut the enemy’s ATK by 25%. So it helps you both hit and survive.', 'It hits one enemy at a time, and the ATK cut is worth nothing where only damage counts.'),
 'Sylvaerie': ('ATK and SPD up', 'After each turn', 'It raises your ATK and SPD after every turn, so you hit harder and act sooner.', 'There is no shield, no healing and no hit of its own.'),
 'Kels': ('Water hit, one target', 'Removes 1 buff', 'It adds a strong Water hit once a turn, and takes a buff off the enemy it hits.', 'It hits one enemy at a time, and it does nothing to keep you alive.'),
 'Armopi': ('DEF up', 'Shield every 3rd turn', 'Your DEF goes up every turn, and every third turn that becomes a shield. The longer the fight, the more you get from it.', 'It deals no damage of its own, so it does little where only damage counts.'),
 'Herbote': ('Heals you', 'When below 80% HP', 'It heals you on every turn you start below 80% HP, and half the time it also clears something bad.', 'It deals no damage of its own, so it does little where only damage counts.'),
 'Nyxarchon': ('Dark hit, wide area', 'Cuts DEF by 10%', 'It adds a Dark hit over a wide area, up to twice every 2 turns, and each hit cuts DEF by 10%, up to three times.', 'The skill does nothing to keep you alive.'),
 'Aegiswing': ('Restores lost HP', 'Then a power boost', 'After 3 turns it gives back half of the HP you lost, then makes you stronger for the rest of the battle.', 'The boost only starts after turn 3, so short fights are over before it helps.'),
 'Pandarial': ('Techniques back sooner', 'More DMG all battle', 'All your Techniques are ready a turn sooner at the start, and you deal more damage for the whole battle.', 'The shorter cooldown only counts once, at the start of the battle.'),
 'Chomusuke': ('Physical hit, small area', 'May cut DEF by 15%', 'It adds a hit on a small group once a turn, with a chance to cut their DEF by 15%.', 'It is an Epic pet, so its stats are low, and the skill does nothing to keep you alive.'),
 'Cabbage Dog': ('Builds up for 7 turns', 'Then a big boost', 'It builds up Sleep for 7 turns, then turns that into Pava, a boost that lasts the rest of the battle.', 'It needs 7 turns to get going, so quick fights end too early.'),
 'Prismora': ('Builds up when you', 'cast without attacking', 'It grows with every Technique that neither damages nor summons. After four of those you enter Clear Heart.', 'If you only attack it never builds up, and then you only get its stats.'),
 'Luminarch Steed': ('Less DMG taken', 'More blocking', 'You take less damage for the first 3 turns, and you block more often for the whole battle.', 'It deals no damage of its own, and you only take less damage for 3 turns.'),
 'Brave Duck': ('Physical hit, wide area', 'Once per turn', 'A giant rubber duck hits a wide area once a turn.', 'The skill does nothing to keep you alive.'),
 'Hexitty': ('Fire hit every turn', 'More DMG from turn 4', 'It adds a Fire hit at the end of every turn, and after four turns you deal more damage yourself as well.', 'It only hits the nearest enemy, so it does less against packs.'),
 'Mumpkin': ('Physical hit, small area', 'Heals you too', 'It adds a hit on a small group and heals you at the same time, up to twice every 2 turns.', 'The healing is worth nothing where only damage counts.'),
}
CHEST = (107, 'Summon', 'Fantomon Chest', 'You pay with Bond Trinkets and get a random prize. Opens at level 50, once you have Arborisfatum: Summon at home.')
SHOP = lambda n: (25, str(n), f'Summon Shop, {n} Summon Crystals', 'Opens at level 50, once you have Arborisfatum: Summon at home.')
EV = lambda t: (0, 'Event only', 'Event only', t)
def where(n, quality, late):
    if n == 'Kels': return [(7, 'Arena Shop', 'Arena Shop, 7,000 Arena Tokens for 10 shards', 'You need 60 shards, and can buy 20 a week. The Arena opens once you clear region 1 of Cinder Ridge.'), SHOP(18)]
    if n == 'Chomusuke': return [EV('The event started on 2 June 2026 in the US and is over. We don’t know if it comes back.')]
    if n == 'Cabbage Dog': return [EV('The event started on 6 July 2026 in the US and is over. We don’t know if it comes back.')]
    if n == 'Mumpkin': return [EV('The event started on 25 October 2026 in the US and is over. We don’t know if it comes back.')]
    if n == 'Luminarch Steed': return [EV('No US date yet. Japan had the event on 23 February 2026.')]
    if n == 'Brave Duck': return [EV('No US date yet. Japan had the event on 30 April 2026.')]
    if quality == 'Epic': return [CHEST]
    if quality == 'Legendary': return [CHEST, SHOP(18)]
    s = SHOP(60)
    return [(25, '60', s[2], f'Expected around {late} (assumed).')] if late else [(25, '60, Summon Shop', s[2], 'Opens at level 50, once you have Arborisfatum: Summon at home.')]
