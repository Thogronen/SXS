"""Classes page (user, 25 Dec: all classes together, every island): one row per playstyle, all kinds of fight side by side. Tap a row: it opens into one card. Overall is only the average, it has no set. Under the score of every fight stand the icons of its own set, Techniques round and Charms square; the scores work as tabs and the chosen set is written out below, with the game's own descriptions and, apart from them, the numbers for the example player.
Alternatives are WHOLE sets next to the main set ("With Energy Burst"), one at a time and never to be mixed: two swaps that are fine alone need not be fine together, so the engine must run every set that is shown. "Replace with" (greyed out) stands only on a skill that is simply better once learned.
Sets and alternatives are EXAMPLES picked by a rule of thumb from the descriptions (role(), LIKE, build()), until the unified engine finds the real ones.
Material: the game's own class cards (UI/Profession ImgProfessionBg_*, copies in out/classcards) with their four colours, the emblem of every promotion as a watermark, the class tree behind.
Letters come from the old ratings (decoded_class_region_tiers) and are examples until the unified engine is done (facts RR001); its Arena letters are a copy of the boss letters, so Arena and Dungeon stay empty.
Stats a class adds are from TbProfessionBaseInfo.FeatureProps."""
import released
import hashlib, json, os, re, sqlite3
from PIL import Image, ImageDraw
import tiers, p_setup as S, p_shrine as A, wiki_links as W
from core import SPRITES
from p_one import trim, url
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); ICO = os.path.join(HERE, '..', '..', 'data', 'icons')
# rows of the page: line, its place in the class list of an island, first class, colour, the card, emblem file per class level
LINES = [('Sorcerer', 0, 'Fashi', 'Blue', '#5981ca', 'Shushi Modaoshi Huimiezhe LegendHuimiezhe Huimiezhe6 Huimiezhe7 Huimiezhe8'),
         ('Sage', 1, 'Fashi', 'Green', '#4f9f88', 'Xianzhe Mishushi Zhangkongzhe LegendZhangkongzhe Zhangkongzhe6 Zhangkongzhe7 Zhangkongzhe8'),
         ('Duelist', 3, 'Zhanshi', 'Red', '#cf5f58', 'Doushi Kuangzhanshi Zhengfuzhe LegendZhengfuzhe Zhengfuzhe6 Zhengfuzhe7 Zhengfuzhe8'),
         ('Knight', 2, 'Zhanshi', 'Yellow', '#bd8a48', 'Huwei Dunjiashi Shouhuzhe LegendShouhuzhe Shouhuzhe6 Shouhuzhe7 Shouhuzhe8')]
FIGHTS = [('Map', 'Packs'), ('Bosses', 'Bosses'), ('Events', 'Events_DPS')]
# playstyles: our own names for the builds the game recommends (TbSkillRecommendInfo), one build id per promotion, Cinder Ridge to Aeperis, and the old rating that fits it (None: never tested)
STYLES = {'Sorcerer': [('Fire', [17, 35, 54, 74, 95, 118, 136], 'Sorcerer_Fire'), ('Light', [19, 34, 53, 73, 94, 113, 135], 'Sorcerer_Light'), ('Wind', [18, 36, 55, 76, 96, 116, 138], None), ('Water', [16, 37, 56, 75, 93, 114, 134], None)],
          'Sage': [('Summoning', [20, 40, 60, 80, 98, 119, 140], 'Sage_Summon'), ('Dark', [21, 38, 58, 81, 101, 122, 139], 'Sage_Debuff'), ('Healing', [22, 39, 59, 78, 102, 121, 143], 'Sage_Healer')],
          'Duelist': [('Blade', [13, 31, 51, 68, 88, 111, 132], 'Duelist'), ('Shadow', [14, 30, 49, 72, 89, 110, 130], None), ('Wind', [15, None, 50, 70, 90, 112, 129], None)],
          'Knight': [('Guard', [11, 23, 45, 63, 83, 106, 126], 'Knight'), ('Attack', [10, 26, 46, 65, 84, 104, 124], None), ('Frost', [9, 25, 44, 64, 85, 107, 128], None)]}
FIRST = {'Mage': [('Attack', 6), ('Support', 8)], 'Warrior': [('Attack', 3), ('Guard', 4)]}      # before the promotion there are two classes, on Verdantglade

# rule of thumb per fight (Overall keeps the game's own build): how much a kind of skill counts there, and how many of a kind fit in one set
LIKE = {1: dict(pull=5, group=4, summon=3, taunt=2, one=1, boost=1), 2: dict(boost=5, one=4, summon=3.5, team=3, group=2, heal=1, shield=1), 3: dict(boost=5, team=4, one=3.5, summon=3.5, group=3), 4: dict(heal=5, shield=4, team=4, taunt=4, pull=3, group=3, summon=3, one=2), 5: dict(stop=5, shield=4, summon=3.5, one=3, heal=3, boost=2, group=2)}
LIKEC = {1: dict(extra=4, aff=3, more=3, crit=3, debuff=3, summon=4, heal=1), 2: dict(crit=4, more=4, aff=4, summon=4, extra=3, debuff=3), 3: dict(more=5, crit=4, aff=4, summon=4, extra=3.5, debuff=2), 4: dict(safe=4, heal=4.5, summon=3.5, extra=3, more=3, crit=2, aff=2, debuff=2, block=3), 5: dict(safe=5, speed=4, block=3.5, summon=3, heal=3, extra=2, more=2, crit=2, aff=2)}
MOST = dict(pull=1, boost=1, team=1, heal=1, shield=1, taunt=1, stop=2, one=3, group=3, summon=4)
GROUP = dict(group=1, pull=1, stop=1, one=2, summon=3, heal=4, shield=4, taunt=4, boost=5, team=5, extra=6, more=6, debuff=6, crit=7, aff=8, safe=9, block=9, speed=10)      # the filter buttons when you pick a skill yourself
NUM = {2: 'two', 3: 'three', 4: 'four'}


def role(x, t):
    """(kind, a few plain words) of a skill, read from the game's own description."""
    has = lambda p: re.search(p, t); el = has(r"caster's (Fire|Water|Wind|Light|Dark) Affinity")
    if x < 10500:
        for p, k, w in ((r'^Summons|^Places', 'summon', 'Summon'), (r'[Pp]ull(?:s|ing) (?:them|all)', 'pull', 'Pulls enemies together'), (r'next damaging Technique.*50% more', 'boost', 'Next hit does 50% more'), (r'next damaging Technique', 'boost', 'Stronger next hit'), (r"^Increases the caster's Crit Rate", 'boost', 'More and bigger crits'), (r'(?:DMG Boost to|Increases ATK for) all allied', 'team', 'Whole team hits harder'),
                        (r'^Heals', 'heal', 'Heals'), (r"caster's Block Rate", 'shield', 'More blocks for a while'), (r'^Grants[^.]*shield', 'shield', 'Shield'), (r'Spirit Mark', 'heal', 'Protects an ally'), (r'^Randomly deals|DMG \d+ times within', 'group', 'Hits a group'), (r'DMG Reduction to all', 'shield', 'Team takes less damage'), (r'max HP of all allied', 'shield', 'More HP for the team'), (r'Taunt', 'taunt', 'Makes enemies target you'), (r'inflict Stun', 'stop', 'Can stun'), (r'inflict Frozen', 'stop', 'Can freeze'), (r'inflict Immobilize', 'stop', 'Can root enemies'),
                        (r'all enemies|random enem|waves of|Randomly deals', 'group', 'Hits a group'), (r'(?:1|one) (?:random )?enemy', 'one', 'Hits one enemy')):
            if has(p): return k, w
        return '', ''
    if el: return 'aff', f'More {el[1]} damage'
    for p, k, w in ((r'[Uu]pon taking lethal|When taking lethal', 'safe', 'Survive a killing blow'), (r'^When an allied adventurer dies', 'safe', 'Revives an ally'), (r'^Grants a shield|grants? (?:a|the caster a) shield|HP into a shield', 'safe', 'Shield'), (r"^Increases the caster's Crit Rate", 'crit', 'More crits'), (r"^Increases the caster's Crit DMG", 'crit', 'Bigger crits'), (r"^Increases the ATK of the caster's summons", 'summon', 'Stronger summons'),
                    (r"caster's (?:healing|Healing) effect", 'heal', 'Stronger heals'), (r'Lifesteal|heals the caster once', 'heal', 'Heals you'), (r"reduces? (?:the caster's )?DMG taken|DMG RES|deal reduced DMG to the caster", 'safe', 'Take less damage'), (r"^Increases? the caster's (?:HP|DEF)", 'safe', 'Tougher'), (r'dealing additional|deals? additional|additionally deals|triggers? Rebound|counterattack', 'extra', 'Extra damage'), (r"DMG dealt|caster's ATK|ATK boost|Mastery|more DMG|DMG increases", 'more', 'More damage')):
        if has(p): return k, w
    for p, k, w in ((r'Block Rate', 'block', 'More blocks'), (r'Block Efficiency', 'block', 'Stronger blocks'), (r'blocks an enemy', 'extra', 'Hits back when you block'), (r"^Increases the caster's SPD", 'speed', 'Faster'), (r'Effect Hit Rate', 'debuff', 'Debuffs land more often'), (r'DEF of all allied', 'safe', 'Tougher team'), (r'ignores a portion', 'more', 'Ignores some defense'), (r'heal (?:all allies|them)', 'heal', 'Heals more allies'), (r'Elemental RES', 'safe', 'Take less damage'), (r'Crit Rate', 'crit', 'More crits'),
                    (r'(?:DMG dealt|deals? increased|increased Technique|increasing their DMG|increases the (?:DMG|damage)|increased DMG)', 'more', 'More damage'), (r'deal(?:s|ing) \w+ DMG', 'extra', 'Extra damage'), (r'inflict Burn', 'debuff', 'Burns the ground'), (r'inflict (?:\d stacks? of )?(Erosion|Electro|Mark|Sigil)', 'debuff', 'More debuffs'), (r'^When 3 of|summon 1', 'summon', 'Extra summons'), (r'heal', 'heal', 'Heals'), (r'[Ss]hield', 'safe', 'Shield'), (r'[Rr]educe', 'safe', 'Take less damage'), (r'summon', 'summon', 'Stronger summons'), (r'Laceration DMG', 'more', 'More damage'), (r'deals? (?:\w+ )?DMG|dealing', 'extra', 'Extra damage'), (r'increase', 'more', 'Makes you stronger')):
        if has(p): return k, w
    return '', ''


def works(T, C, say, nm):
    """One or two easy sentences on why a set works together, only from what the game's own descriptions say; *name* is drawn bold. The first link found wins, the most telling kind first."""
    has = lambda L, p: [x for x in L if re.search(p, say[x])]; many = lambda n: {4: 'All your Techniques', 3: 'Most of your Techniques'}[n]; N = lambda L: f'*{nm[L[0]]}*'; core = 'a core piece of your kit'
    a, b = has(C, r"Increases the caster's Block Rate"), has(C, r'time the caster blocks')
    if a and b: return f'You block a lot with {N(a)}, and every block sets off {N(b)}. Keep those two together.'
    for st, do in (('Erosion', 'puts Erosion on enemies'), ('Burn', 'sets the ground on fire'), ('Frozen', 'freezes enemies'), ('Laceration', 'makes enemies bleed'), ('Electro', 'electrifies enemies')):
        a = has(T + C, rf'inflicts?(?: \d stacks? of)? {st}'); b = [x for x in has(C + T, st if st != 'Frozen' else 'target frozen') if x not in a]
        if a and b: return f'{N(a)} {do} and {N(b)} feeds off that. Keep those two together.'
    a, b = has(C, r"[Ii]ncreases the caster's Crit Rate"), has(C, r'Crit DMG to an enemy')
    if a and b: return f'You want crits here. {N(a)} gives you more of them, and every crit sets off {N(b)}.'
    n, b = len(has(T, r'^Summons ')), has(C, r"caster's summons?|caster's (?:\d )?random summon")
    if n > 1 and b: return f'You bring {NUM[n]} summons, which makes {N(b)} {core}.'
    n, b = len(has(T, r'[Hh]eal')), has(C, r"healing effects|heals allies|healing an ally|caster's Healing effect")
    if n > 1 and b: return f'You bring {NUM[n]} heals, which makes {N(b)} {core}.'
    a, b = has(T, r'[Gg]rant\w* (?:\w+ ){0,6}shield|gains? (?:\w+ ){0,3}shield'), has(C, r"when the caster is shielded|caster's shield is fully broken|strengthens shields")
    if a and b: return f'You will have a shield up a lot with {N(a)}, which makes {N(b)} {core}.'
    a, b = has(T, r'Taunt'), has(C, r'affected by Taunt')
    if a and b: return f'{N(a)} makes enemies go for you, and {N(b)} makes them hit you softer.'
    for e in ('Fire', 'Water', 'Wind', 'Light', 'Dark', 'Physical'):
        n = len(has(T, rf'(?i:deal(?:s|ing)) (?:\w+ ){{0,3}}{e} (?:\w+ )?DMG')); b = has(C, rf"(?:Technique deals|Techniques? that deals?) {e} (?:Crit )?DMG|casting a {e} Technique|uses a {e} Technique") or has(C, rf'{e} Affinity')
        if n > 2 and b: return f'{many(n)} deal {e} damage, which makes {N(b)} {core}.'
    b = has(C, r"caster's Technique deals DMG to an enemy"); a = has(T, r'(?i)\b(?:\d+(?: to \d+)? times|twice|\d+ waves|waves of)\b')
    if b and a: return f'{" and ".join(f"*{nm[x]}*" for x in a[:2])} {"hit" if len(a) > 1 else "hits"} many times over, and that is the point: more hits, more chances for {N(b)} to go off.'
    if b: return f'{N(b)} wants a Technique that hits many times. These mostly hit once.'
    n = len(has(T, r'all enemies'))
    return f'{many(n)} hit several enemies at once, so groups go down quickly.' if n > 2 else ''


def data():
    c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); isl = S.P3.data()['isl']; J = json.loads
    props = {p: J(f) for p, f in c.execute('select Profession, FeatureProps from TbProfessionBaseInfo where Rank > 0')}
    B = {i: (p, J(a), J(s), J(k or '[]')) for i, p, a, s, k in c.execute('select Id, Profession, ActiveSkillList, PassiveSkillList, CoreSkillList from TbSkillRecommendInfo')}
    T = {(i, sc, k): float(d) for i, sc, k, d in c.execute('select region_id, scenario, kit_key, dps from decoded_class_region_tiers')}
    top = {(i, sc): max(v for (a, b, _), v in T.items() if (a, b) == (i, sc)) for i in range(8) for _, sc in FIGHTS}
    learn = {p: J(s or '[]') for p, s in c.execute('select Profession, Skills from TbProfessionBaseInfo')}
    names = dict(c.execute('select id, name from items where id between 10000 and 11000')); tx = json.load(open(released.path('data/text/resolved_keys.json'), encoding='utf-8'))['keys']
    say = {x: re.sub('<[^>]+>', '', tx.get(f'item_{x}_func_desc', {}).get('5eaa2fd3') or '') for x in names}
    out = []; used = set()
    R1 = {x: role(x, t) for x, t in say.items()}; kind = lambda x: R1[x][0]; fam = lambda name, k, m: list(dict.fromkeys(x for j in range(k, -1, -1) for _, ids, _ in STYLES[name] if ids[j] for x in B[ids[j]][m]))
    dmg = ('one', 'group', 'stop'); big = lambda x: 'dmg' if kind(x) in dmg else kind(x)
    odd = r'(?:deals?|dealing|casting a|uses a) (?:Fire|Water|Wind|Light|Dark|Physical) (?:Crit )?(?:DMG|Technique)|Burn|Erosion|[Ss]ummon|block|shielded|heal|Wind Orb|Blast Spirit|Affinity|Cold'
    def build(ids, k, want, name=None):
        """per fight (Map to Arena) [4 Techniques, 4 Charms, why the set works, other sets], a skill as [skill, the better one not learned yet or 0], another set as [0 Technique / 1 Charm, place, skill, not learned yet]; then the core skills"""
        if ids[k] is None: return None
        p, a, s, core = B[ids[k]]; assert p == want, (ids[k], p, want); own = [a, s]
        pool = [list(dict.fromkeys(x for j in range(k, max(-1, k - 3), -1) if ids[j] for x in B[ids[j]][m])) for m in (1, 2)]; wide = [fam(name, k, m) if name else pool[m - 1] for m in (1, 2)]
        new = [[x for x in own[m][1:] if not any(x in B[ids[j]][m + 1] for j in range(k) if ids[j])] for m in (0, 1)]; mi = [new[m][0] if new[m] and len(pool[m]) > 5 else None for m in (0, 1)]
        healer = sum(kind(x) == 'heal' for x in a) > 1; mages = [x for x in wide[0] if kind(x) in ('pull', 'boost') and (x in pool[0] or not re.search(r'Doom DMG', say[x]))]; out = []
        for f in range(1, 6):
            L = [list(a), list(s)]; V = []
            if f:
                for m, W in ((0, LIKE[f]), (1, LIKEC[f])):
                    cand = list(dict.fromkeys(own[m] + pool[m] + (mages if m == 0 else []))); v = lambda x: W.get(kind(x), 0) + (1.2 if x in own[m] else 0) + (9 if x in core or x == own[m][0] else 0); got = []; n = {}
                    for x in sorted(cand, key=lambda x: -v(x)):
                        q = kind(x); top = 4 if healer and q == 'heal' else MOST.get(q, 4) if m == 0 else 2
                        if len(got) < 4 and n.get(q, 0) < top: got.append(x); n[q] = n.get(q, 0) + 1
                    got += [x for x in own[m] + cand if x not in got][:4 - len(got)]; rest = [x for x in got if x not in own[m]]; L[m] = [x if x in got else rest.pop(0) for x in own[m]]      # what stays keeps its place
            why = works(L[0], L[1], say, names); keep = {x for x in L[0] + L[1] if f'*{names[x]}*' in why} | set(core); shown = set(L[0] + L[1]); S = []; fight = sum(kind(x) in dmg + ('pull',) for x in L[0]) > 1
            for m in (0, 1):
                z = [[x, 0] for x in L[m]]; x = mi[m]
                if x in L[m]:      # not learned yet: the skill to use until then stands in front
                    c = [y for y in pool[m] if y not in L[m] and y != x]; r = next((y for y in c if big(y) == big(x)), c[0] if c else None)
                    if r and big(r) == big(x): z[L[m].index(x)] = [r, x]
                    elif r: z[L[m].index(x)] = [r, 0]; V.append([m, L[m].index(x), x, 1])
                    if r: shown.add(r)
                S.append(z)
            for m in (0, 1):      # another good choice that does something else
                have = {kind(z[0]) for z in S[m]}; L2 = pool[m] + (mages if m == 0 else [q for q in wide[m] if not re.search(odd, say[q])])
                for z in reversed(S[m][1:]):
                    if any(v[0] == m for v in V): break
                    if z[1] or z[0] in keep: continue
                    me = kind(z[0]); ks = (dmg if me == 'boost' else (('boost', 'team', 'pull') if fight else ()) + ('heal', 'shield')) if m == 0 else ((('extra', 'more', 'crit') if fight else ()) if me in ('safe', 'heal') else ('safe', 'heal'))
                    x = next((x for q in ks if q != me and (q not in have or q in dmg + ('extra', 'more', 'crit')) for x in L2 if kind(x) == q and x not in shown and x != mi[m]), None)
                    if x: V.append([m, S[m].index(z), x, 0]); shown.add(x); break
            used.update(shown); out.append(S + [why, V])
        return [out, core]
    def props_of(p): f = props[p]; return [[f.get(k, 0) / 100 for k in ks] for ks in (('BaseAttackRate', 'BaseMaxHpRate', 'BaseDefenceRate', 'BaseSpeedRate'), ('BlockAvoidPercent', 'CritAvoidPercent', 'CureAddPercent', 'CritRatePercent', 'BlockPercent'))]
    for l, (name, pos, first, col, hexa, ranks) in enumerate(LINES):
        R = [first] + ranks.split(); st = []
        for n, ids, kit in STYLES[name]:
            sc = [[None] * 3] + [[round(T[i, f, kit] / top[i, f] * 100) for _, f in FIGHTS] if kit else [None] * 3 for i in range(1, 8)]; st.append(dict(n=n, b=[None] + [build(ids, k, R[k + 1], name) for k in range(7)], s=sc))
        P = {}      # every skill this class line can learn, and from which island on (the game's own class lists)
        for z, r in enumerate(R):
            for x in learn[r]:
                if say.get(x): P.setdefault(x, z)
        used.update(P); out.append(dict(n=name, q=[[x, z] for x, z in P.items()], c=hexa, a=l, k=[isl[i]['cls'][pos] for i in range(8)], p=[props_of(r) for r in R], w=st))
    one = [dict(n=n, c=out[a]['c'], a=a, k=[n] * 8, p=[props_of(LINES[a][2])], w=[dict(n=w, b=[build([x], 0, LINES[a][2])], s=[[None] * 3]) for w, x in FIRST[n]]) for n, a in (('Mage', 0), ('Warrior', 2))]
    used = sorted(used); terms = {}; info = W.skills(set(used))[0]; am = amounts(used, [20] + [i['cap'] for i in isl[:7]], say)
    def meta(k):      # element, cooldown and kind, in the game's words
        el = re.search(r'\b(Fire|Water|Wind|Light|Dark|Physical) (?:\w+ )?DMG', say[k]); cd = info[k]['cd']; t = info[k]['tags']; L = [el[1] + ' damage' if el else '', *('single hit' if x == 'Single-Hit DMG' else x.lower() for x in t if x != 'DMG' or not el), cd and f'cooldown {cd} turn' + 's' * (cd > 1)]; s = ', '.join(x for x in L if x).replace('dmg', 'damage'); return s[:1].upper() + s[1:] if k < 10500 else ''
    text = {k: W.linked(k, terms) or say[k] for k in used}      # the full description; words the game explains are marked for read() and glos()
    return out, one, [i['n'] for i in isl], [i['cap'] for i in isl], [[k, names[k], text[k], am[k], GROUP.get(kind(k), 0), meta(k)] for k in used], [list(t) for t in terms]


def amounts(used, levels, say):
    """the numbers behind a description, per island: skill level = the level you arrive with, a rank that grows with the island (GROW, example player), never below the one a skill of its colour starts at. Same sums as the wiki (wiki_scaling)."""
    return _amounts(tuple(used), tuple(levels), say)


_CACHE = {}; GROW = [1, 3, 6, 10, 13, 16, 20, 24]
def _amounts(used, levels, say):
    import csv, wiki_scaling as SC
    if (used, levels) in _CACHE: return _CACHE[used, levels]
    c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); q = dict(c.execute('select id, quality from items')); rk = {'Blue': 1, 'Purple': 3, 'Orange': 6}
    old = SC.LV; SC.LV = list(levels)
    try: t = SC.build({}, {x: x for x in used}, {}, {}, lambda x: x)
    finally: SC.LV = old
    cv = t['cv']; o = {}
    for x in used:
        y = t['by'].get(x); stat = next((v for k, v in (('DEF', 'DEF'), ('max HP', 'HP')) if re.search(rf"based on (?:the |their |its )?(?:caster's )?(?:own )?{k}", say[x])), None); n = re.search(r'DMG (?:once |)?(\d+(?: to \d+)?) times|DMG (twice)|Launches (\d+) waves', say[x]); n = n and ('2' if n[2] else n[1] or n[3]); L = [''] * len(levels)
        for i in range(len(levels)):
            r = max(rk.get(q[x], 1), GROW[i]) - 1
            if y and y[0] == 's': 
                P = {w: f"{cv[a][r] * 100:.3g}% {stat or src} + {round(cv[b][r] * cv[d][i]):,}" for w, src, a, b, d in y[1]}; lead = int(n) - 1 if 'Last hit' in P and n and n.isdigit() else n
                L[i] = [[f'{lead} hits of' if w == 'Damage' and lead else 'Last hit' if w == 'Last hit' else 'Damage' if w == 'Damage' else w, t] for w, t in P.items()]
            elif y and y[0] == 'c': v = cv[y[3]][i] * cv[y[4]][r]; L[i] = [[y[1], f'+{v:.1f}%' if y[2] else f'+{round(v):,}']]
        o[x] = L if any(L) else 0
    _CACHE[used, levels] = o; return o


EMBLEMS = [(k, l[4]) for l in LINES for k in [l[2]] + l[5].split()[:7]]      # every class of every line, on a disc of the line's colour: id -(line * 8 + island + 1)


FRAME = {'Blue': (12, 34), 'Green': (12, 32), 'Red': (32, 33), 'Yellow': (32, 33)}   # the game draws a white frame round each card; this is where the picture inside it starts


def skname(used):      # named after its contents: other sets make another picture
    return 'skills_' + hashlib.md5(repr(['ring', EMBLEMS] + [u[:2] for u in used]).encode()).hexdigest()[:8]


def sheets(used):
    """class_cards: the four cards; class_skills_*: every Technique and Charm of the builds; a Charm keeps the game's own ring with four points, which tells the two apart."""
    a, k = (os.path.join(SPRITES, f'class_{n}.webp') for n in ('faces', skname(used)))
    if not os.path.exists(a):
        o = Image.new('RGBA', (4 * 452, 564))
        for i, l in enumerate(LINES): x, y = FRAME[l[3]]; o.paste(Image.open(os.path.join(HERE, 'out', 'classcards', f'S_ImgProfessionBg_{l[3]}.png')).convert('RGBA').crop((x, y, x + 452, y + 564)), (i * 452, 0))
        o.save(a, quality=90, method=6)
    if not os.path.exists(k):
        o = Image.new('RGBA', (10 * 80, -(-(len(used) + len(EMBLEMS)) // 10) * 80))
        for i, (n, col) in enumerate(EMBLEMS, len(used)):
            disc = Image.new('RGBA', (312, 312)); ImageDraw.Draw(disc).ellipse((0, 0, 311, 311), fill=col); m = Image.open(os.path.join(HERE, '..', '..', 'data', 'icons', 'classes', f'{n}.png')).convert('RGBA'); m = m.crop(m.getbbox()); m.thumbnail((216, 216), Image.LANCZOS); disc.alpha_composite(m, ((312 - m.width) // 2, (312 - m.height) // 2)); o.paste(disc.resize((78, 78), Image.LANCZOS), (i % 10 * 80 + 1, i // 10 * 80 + 1))
        for i, (s, *_) in enumerate(used): trim(f'items/{s}'); m = Image.open(os.path.join(SPRITES, f'trim_items_{s}.png')).convert('RGBA'); m = m.resize((78, round(78 * m.height / m.width)), Image.LANCZOS); o.paste(m, (i % 10 * 80 + (80 - m.width) // 2, i // 10 * 80 + (80 - m.height) // 2))
        o.save(k, quality=90, method=6)
    t = os.path.join(SPRITES, 'class_tree.webp')
    if not os.path.exists(t): Image.open(os.path.join(HERE, 'out', 'classcards', 'S_ImgBg_Tree.png')).convert('RGBA').save(t, quality=88, method=6)


CSS = A.CSS[A.CSS.index('.sh *'):A.CSS.index('/* the stone wall */')] + """
.clp{position:relative;width:1440px;height:900px;overflow:hidden;font-family:F2;color:#23252b;--top:#dcdee4;--pn:#fbfaf6;--ink:#23252b;--mu:#5d606a;--hr:rgba(40,44,60,.14);--sl:rgba(40,44,60,.07);background:linear-gradient(rgba(233,230,248,.22),rgba(233,230,248,.4)),url(@HALL) 50% 22%/cover}.clp.n{--top:#23273a;--pn:#262a36;--ink:#f1f1ee;--mu:#b4b8c4;--hr:rgba(220,226,255,.15);--sl:rgba(220,226,255,.08);color:#f1f1ee;background:linear-gradient(rgba(12,11,32,.52),rgba(12,11,32,.66)),url(@HALL) 50% 22%/cover}
.clt{position:absolute;left:160px;top:120px;width:640px;height:900px;background:url(@TREE) 50% 50%/contain no-repeat;opacity:.75}.n .clt{opacity:.07}.clt{display:none}
.sbar .fx{display:flex;gap:4px;margin-left:0}.sbar .fx button{height:42px;padding:0 15px;border-radius:10px;font:600 15px/42px F2;color:#c4c4bf;transition:background-color .2s}.sbar .fx button:hover{background:#3b3b38}.sbar .fx .on,.sbar .fx .on:hover{background:#e4e793;color:#2a2a2a;font-weight:700}.sbar .fx .off{color:#85857f;pointer-events:none}.sbar .fx .off small{font:600 13px/42px F2;margin-left:5px}.sbar .exm{margin-left:auto;font:600 14.5px/20px F2;color:#ffd98a}
.sbar .ic i.im{width:34px;height:34px;border-radius:50%}
.ctb{position:absolute;left:40px;right:40px;top:158px;bottom:0;overflow:auto;scrollbar-width:none;padding-bottom:16px}.chd,.crw{display:grid;grid-template-columns:var(--g);align-items:center}.chd{position:sticky;top:0;z-index:3;padding-left:176px;height:34px;margin-bottom:6px;border-radius:12px;background:var(--pn);box-shadow:0 4px 12px rgba(24,28,44,.22);font:700 14.5px/18px F2;color:var(--mu)}.chd span,.chd button{text-align:center;font:inherit;color:inherit;white-space:nowrap}.chd span:first-child{text-align:left;padding-left:18px}.chd .on{color:var(--ink)}.chd .off{opacity:.65}
.cbk{position:relative;display:grid;grid-template-columns:176px 1fr;margin-bottom:7px;border-radius:16px;background:linear-gradient(100deg,var(--cc) 150px,color-mix(in srgb,var(--cc) 74%,#1d2030));box-shadow:0 4px 12px rgba(24,28,44,.24);overflow:hidden}.n .cbk{background:linear-gradient(100deg,color-mix(in srgb,var(--cc) 88%,#1d2030) 150px,color-mix(in srgb,var(--cc) 60%,#1d2030))}
.cwh{position:relative;overflow:hidden;container-type:size}.cwh i{position:absolute;left:50%;top:calc(-1*max(3cqh,10px));width:max(190px,87.5cqh);aspect-ratio:452/564;transform:translateX(-50%);background:url(@CARDS) 0 0/400% 100% no-repeat}.cwh:after{content:"";position:absolute;inset:auto 0 0;height:74px;background:linear-gradient(transparent,rgba(18,20,32,.88))}.cwh b{position:absolute;left:13px;right:6px;bottom:7px;z-index:1;font:900 18px/22px F1;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.5)}.cwh small{display:block;font:600 13px/16px F2;color:#e2e5ee}
.crw{height:37px;color:#fff;cursor:pointer;transition:background-color .2s}.crw+.crw,.cdt+.crw{border-top:1px solid rgba(255,255,255,.13)}.crw:hover{background:rgba(255,255,255,.1)}.crw.on,.crw.on:hover{height:44px;background:color-mix(in srgb,var(--cc) 90%,#10121c);color:#fff}.crw.on .cll{color:#fff;height:44px}.crw.on .cll.no{color:rgba(255,255,255,.6)}.crw.on .cnm{font-size:17px}.cnm{display:flex;align-items:center;gap:10px;padding-left:16px;font:700 15.5px/20px F2;white-space:nowrap}.ski{display:inline-block;flex:none;width:28px;height:28px;border-radius:50%;background-image:url(@SKILLS);background-size:1000% auto}
.cll{display:flex;align-items:center;justify-content:center;gap:8px;height:37px;font:600 14px/20px F2;color:rgba(255,255,255,.85)}.ltF{--i:#ff8a7a}.cll em{width:27px;height:27px;border-radius:8px;background:rgba(15,16,22,.86);font:900 15px/27px F1;text-align:center;color:var(--i)}.cll span{width:24px;text-align:left}.cll.no span{width:auto}.cll.no{color:rgba(255,255,255,.5)}.cll.co{background:rgba(16,18,28,.2)}
.cdt{display:grid;grid-template-columns:minmax(0,1fr) 900px;background:var(--pn);color:var(--ink);padding-bottom:12px}.cdt h3{margin:0;font:800 14.5px/24px F1}.cdt p{margin:0 0 7px;font:500 15px/20px F2}.cab{padding:6px 20px 0 18px}.cab p b{font-weight:800}.cab h3{margin-top:12px}
.cgr{border-left:1px solid var(--hr)}
.csw{display:grid;grid-template-columns:repeat(6,150px);height:88px}.csw>span{display:grid;grid-template-rows:28px 28px;gap:8px;align-content:center;padding-left:15px;font:700 14.5px/28px F2;color:var(--mu);background:var(--sl);box-shadow:inset 0 -1px var(--hr)}.csw button{display:grid;grid-template-columns:repeat(4,28px);gap:8px 4px;justify-content:center;align-content:center;background:var(--sl);border-left:1px solid var(--hr);box-shadow:inset 0 -1px var(--hr);cursor:pointer}.csw button:hover{background:var(--hr)}.csw .on,.csw .on:hover{background:none;box-shadow:inset 0 3px var(--cc)}.csw button:not(.on) .ski{opacity:.72}.csw .ski{width:28px;height:28px}
.n .ski.ch{filter:drop-shadow(0 0 1px rgba(255,255,255,.55))}.ski.ch{transform:scale(1.14)}.ski.gr,.n .ski.gr{filter:grayscale(1);opacity:.6}
.cvs{display:flex;align-items:center;gap:6px;height:48px;padding:0 15px;font:600 14px/18px F2;color:var(--mu)}.cvs button{display:flex;align-items:center;gap:7px;height:34px;padding:0 13px;border-radius:10px;font:600 14.5px/20px F2;color:var(--ink);background:var(--sl);cursor:pointer;white-space:nowrap}.cvs button:hover{background:var(--hr)}.cvs .on,.cvs .on:hover{background:var(--cc);color:#fff}.cvs .ski{width:22px;height:22px}.cvs em{font-style:normal;margin-left:8px;white-space:nowrap}
.cse{display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:0 14px 4px}.cbx{border-radius:12px;align-self:start;padding:0 13px 2px;background:var(--sl)}.cbx h3{margin:0 -13px 3px;padding:0 13px;border-radius:12px 12px 0 0;font:800 15px/30px F1;color:#fff;background:color-mix(in srgb,var(--cc) 88%,#1d2030)}.cbx.ch h3{color:var(--ink);background:color-mix(in srgb,var(--cc) 30%,var(--pn))}
.csl+.csl{border-top:1px solid var(--hr)}.cln{display:flex;align-items:center;gap:10px;height:42px;white-space:nowrap;cursor:pointer}.cln:hover b{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}.cln b{font:700 15.5px/20px F2}.csl .ski.bg{width:32px;height:32px}.csl .ski.nw{outline:2px solid var(--cc);outline-offset:1px}.cln u{flex:none;margin-left:auto;width:7px;height:7px;margin-right:3px;border:solid var(--mu);border-width:0 2px 2px 0;transform:translateY(-2px) rotate(45deg)}.op .cln u{transform:translateY(2px) rotate(225deg)}.cds{padding:0 4px 10px 42px}.cds p{margin:0;font:500 14px/18px F2;color:var(--mu)}
.cvs .cmk{margin-left:auto;background:none;box-shadow:inset 0 0 0 1.5px var(--cc)}
.clp{--ob:#3a3f50}.n{--ob:#343a4c}

.cmy .cse{padding-top:12px}.cmy .cse{grid-template-columns:1fr}.cfr{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px 8px;padding:4px 0 8px}.cmy .csl,.cmy .csl+.csl{display:flex;align-items:center;gap:8px;height:48px;padding:0 6px;border:0;border-radius:10px;text-align:left;min-width:0}.cmy .csl small{flex:none;width:12px;text-align:center;font:900 14px/20px F1;color:var(--mu)}.cmy .csl:hover{background:var(--sl)}.cmy .csl.at{background:var(--pn);box-shadow:0 0 0 2px var(--cc)}.cmy .csl b{font:700 14.5px/17px F2;color:var(--ink)}.cmy .nil b{color:var(--mu)}.ski.em.em{background:none;transform:none;border-radius:50%;box-shadow:inset 0 0 0 2px var(--hr)}
.cmy .csl,.cpk{touch-action:pan-y;user-select:none;cursor:grab}.cmy .cab{display:flex;flex-direction:column}.cnh{display:flex;align-items:center;gap:10px;margin:6px 0 5px}.cnh b{font:800 16px/20px F1}.cnh .ski{width:34px;height:34px}.cnw p{margin:0 0 5px!important;font:500 14.5px/19px F2!important;color:var(--mu)}.cnw .cnr{margin:0 0 6px}
.cme{font:700 13.5px/18px F2;color:var(--ink);margin-bottom:3px}.cme:empty{display:none}.cds p,.cnw p{white-space:pre-line}.cds p u,.cnw p u{text-decoration-color:color-mix(in srgb,currentColor 55%,transparent);text-underline-offset:2.5px;font-weight:600}.cgl:empty{display:none}.cgl{margin-top:7px;padding-top:6px;border-top:1px solid var(--hr)}.cgl p{font:500 13.5px/17px F2!important;margin:0 0 5px!important}.cgl b{color:var(--ink);font-weight:700}
.cmy .cnw{flex:1 1 0px;min-height:0;overflow-y:auto;scrollbar-width:thin;margin-right:-12px;padding-right:12px}.cmy .cac{text-wrap:balance;flex:none;min-height:36px;margin-top:8px;padding:5px 12px;border-radius:10px;background:var(--cc);color:#fff;font:700 14.5px/18px F2}.cmy .cac:hover{filter:brightness(1.1)}.cmy .cac.ot{background:var(--sl);color:var(--ink)}.cmy .cac.ot:hover{background:var(--hr);filter:none}
.msk{position:absolute;left:40px;right:40px;top:158px;bottom:16px;display:grid;grid-template-columns:300px 1fr;border-radius:16px;overflow:hidden;background:var(--pn);box-shadow:0 4px 14px rgba(24,28,44,.22)}
.msk aside{display:flex;flex-direction:column;min-height:0;overflow:auto;scrollbar-width:none;padding:14px 16px;border-right:1px solid var(--hr)}
.mln{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.clp .mln button{display:flex;align-items:center;gap:7px;height:38px;padding:0 7px;border-radius:11px;background:var(--sl);font:700 14px/16px F2;color:var(--ink);cursor:pointer}
.mln .ski{width:26px;height:26px}
.clp .mln button.on{background:var(--cc);color:#fff}
.mct{margin:12px 0 0;font:600 14px/22px F2;color:var(--mu)}.mct b{font:900 20px/22px F1;color:var(--ink);margin-right:4px}
.mhw{margin:2px 0 10px;font:600 13px/16px F2;color:var(--mu)}
.msk .mpl{margin-left:auto;flex:none;height:28px;padding:0 13px;border-radius:14px;white-space:nowrap;font:700 13px/28px F2;background:rgba(47,125,91,.17);color:color-mix(in srgb,#2f9d6b 70%,var(--ink))}.msk .mpl.off{background:none;color:var(--mu);box-shadow:inset 0 0 0 1.5px var(--mu)}.mds{border-top:1px solid var(--hr);padding-top:10px}.mds>em{display:block;margin:2px 0 4px;font:700 12.5px/16px F2;font-style:normal;color:var(--mu)}
.mls{overflow:auto;min-height:0;padding:0 16px 16px}
.mls h3{position:sticky;top:0;z-index:2;display:flex;align-items:center;justify-content:flex-start;text-align:left;gap:8px;margin:0;padding:12px 0 8px;background:var(--pn);border-bottom:1px solid var(--hr);font:900 16px/28px F1;color:var(--ink)}
.mls h3 .ski{width:28px;height:28px}.mls h3 small{font:700 13px/16px F2;color:var(--mu)}
.mls h3 span{margin-left:auto;display:flex;gap:4px}
.clp .mls h3 button{height:28px;padding:0 12px;border:1px solid var(--hr);border-radius:9px;background:none;font:700 13px/16px F2;color:var(--ink);cursor:pointer}
.clp .mls h3 button.on{background:var(--sl);color:var(--mu)}
.mls section>div{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding-bottom:6px}
.mls h4{margin:8px 0 4px;font:700 13px/16px F2;color:var(--mu)}
.mgr{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}
.clp .mk{display:flex;align-items:center;gap:8px;min-width:0;height:44px;padding:0 6px;border-radius:11px;background:var(--sl);text-align:left;font:700 13.5px/15px F2;color:var(--ink);user-select:none;cursor:pointer;box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--cc) 55%,transparent)}
.mk .ski{flex:none;width:32px;height:32px}.mk span{min-width:0}
.clp .mk:hover{box-shadow:inset 0 0 0 2px var(--cc)}
.clp .mk.off{background:none;box-shadow:inset 0 0 0 1px var(--hr);color:var(--mu)}
.mk.off .ski{filter:grayscale(1);opacity:.35}
.cpk.no>*{filter:grayscale(1);opacity:.5}.cft{display:flex;justify-content:flex-end;align-items:center;gap:10px;padding:10px 14px 12px;background:var(--pn);color:var(--ink);font:700 15px/20px F2;border-top:1px solid var(--hr)}.cft button{width:160px;height:40px;border-radius:10px;font:800 15px/40px F1;text-align:center}.cft button.cdl{background:#c8433a;color:#fff}.cft button.cdl:hover{background:#dc5046}.cft button.ckp{background:var(--sl);color:var(--ink)}.cft button.ckp:hover{background:var(--hr)}
.cre{position:relative;display:block}.cre input{width:208px;height:32px;padding:0 28px 0 8px;margin-left:-8px;border:0;outline:0;border-radius:8px;background:none;color:inherit;font:700 17px/32px F2}.cre:hover input,.cre input:focus{background:var(--sl)}.cre input:focus{box-shadow:inset 0 0 0 2px var(--cc)}.cre svg{position:absolute;right:15px;top:8px;width:16px;height:16px;color:var(--mu);pointer-events:none}.cun.cun{display:inline-block;margin-left:12px;padding:0 13px;background:#e4e793;color:#2a2a2a;font-weight:700}

.cvt{background:var(--pn);border-bottom:1px solid var(--hr);padding:4px 0}.cvt h3{margin:0;padding:6px 18px 4px;font:800 14.5px/24px F1;color:var(--ink)}.cvr.cva{height:32px;border:0}.cva .cll{height:32px}.cva .cvn{padding-left:18px}.cvn em{width:18px;text-align:right;font:700 13.5px/18px F2;font-style:normal;color:var(--mu)}.cva.me .cvn em{color:#fff}.cyr{border-top:1px solid rgba(255,255,255,.13)}.cyr>.crw{background:rgba(255,255,255,.17)}.cyr>.crw.on{background:color-mix(in srgb,var(--cc) 90%,#10121c)}.cyc{font:800 12px/18px F1;font-style:normal;padding:0 8px;border-radius:9px;background:#e4e793;color:#2a2a2a}.cbb{display:inline-block;flex:none;height:28px;padding:0 9px 0 7px;border-radius:14px;background:rgba(255,255,255,.16);font:700 13.5px/28px F2;white-space:nowrap}.crw:hover .cbb{background:rgba(255,255,255,.28)}.crw.on .cnm{gap:7px;padding-left:9px}.crw.on .cre input{width:154px;font-size:16px}.crw.on .cre svg{color:rgba(255,255,255,.7);right:6px}.crw.on .cre:hover input,.crw.on .cre input:focus{background:rgba(255,255,255,.16)}.crw.on .cre input:focus{box-shadow:inset 0 0 0 2px #fff}.crw.on .cic:hover,.crw.on .cic[aria-expanded=true]{box-shadow:0 0 0 2px #fff}.cmkr{display:flex;align-items:center;gap:14px;min-height:36px;padding:0 14px 0 10px;border-top:1px dashed rgba(255,255,255,.35);color:#fff;font:600 14px/20px F2}.cmkr .cnew{display:flex;align-items:center;gap:8px;height:30px;padding:0 12px 0 6px;border-radius:9px;font:700 15px/20px F2;color:#fff}.cmkr .cnew:hover{background:rgba(255,255,255,.14)}.cnew b{width:22px;height:22px;border-radius:50%;background:rgba(255,255,255,.22);font:900 16px/21px F1;text-align:center}.cmkr>span{margin-left:auto}.cva.on{background:color-mix(in srgb,var(--cc) 16%,var(--pn))}.cva.me,.cva.me:hover{background:var(--cc);cursor:default}.cva.me .cvn>span,.cva.me .cll{color:#fff}

.cpb{margin:8px 14px 0;padding-top:10px;border-top:1px solid var(--hr)}.ckn{display:flex;align-items:center;gap:3px;margin-bottom:7px}.ckn button{height:30px;padding:0 11px;border-radius:9px;font:600 14px/30px F2;color:var(--mu)}.ckn button:hover{background:var(--sl)}.ckn .on,.ckn .on:hover{background:var(--sl);color:var(--ink);font-weight:700}.cty{display:flex;margin-right:10px;padding:2px;border-radius:11px;background:var(--sl)}.cty .on,.cty .on:hover{background:var(--cc);color:#fff}
.cpl{height:272px;overflow-y:auto;padding:0 3px;scrollbar-width:thin}.cpl h4{position:sticky;top:0;z-index:1;display:flex;align-items:center;gap:7px;margin:0;padding:3px 3px 2px;background:var(--pn);font:800 13.5px/22px F1;color:var(--mu)}.cpl h4 .ski{width:20px;height:20px}.cpg{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:3px 6px;padding:2px 0 8px}.cpk{display:flex;align-items:center;gap:7px;height:36px;padding:0 5px;border-radius:9px;text-align:left;min-width:0;font:600 13.5px/15px F2!important;color:var(--ink)}.cpk .ski{width:30px;height:30px}.cpk span{min-width:0}.cpk:hover{background:var(--sl)}.cpk.on{box-shadow:0 0 0 2px var(--cc)}.cpk.us>*{opacity:.38}
.cgh.cgh{position:absolute;z-index:20;width:46px;height:46px;margin:-23px 0 0 -23px;opacity:1;pointer-events:none;filter:drop-shadow(0 5px 9px rgba(0,0,0,.45))}.drg,.drg *{cursor:grabbing!important}.cmy .fit{box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--cc) 60%,transparent)}.cmy .csl.ovr{background:color-mix(in srgb,var(--cc) 30%,var(--pn));box-shadow:0 0 0 2.5px var(--cc)}
.cvr{display:grid;grid-template-columns:var(--g);align-items:center;height:46px;background:var(--pn);color:var(--mu);border-top:1px solid var(--hr);border-bottom:1px solid var(--hr)}.cvr .cll{color:var(--mu)}.cvn{display:flex;align-items:center;gap:8px;padding-left:12px;white-space:nowrap}.cvn>span{margin-left:2px;font:700 15px/18px F2;color:var(--ink)}.cvn small{display:block;font:600 13px/15px F2;color:var(--mu)}.cip{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:9px 14px;background:var(--pn);border-bottom:1px solid var(--hr)}.cip button{width:40px;height:40px;padding:4px;border-radius:50%}.cip button:hover{background:var(--sl)}.cip .on{box-shadow:0 0 0 2.5px var(--cc)}.cip .ski{display:block;width:32px;height:32px}.cip s{width:1px;height:28px;margin:0 6px;background:var(--hr)}.cnm .cic{position:relative;flex:none;width:34px;height:34px;margin:0 -3px;padding:3px;border-radius:50%}.cnm .cic .ski{display:block}.cnm .cic:hover,.cnm .cic[aria-expanded=true]{box-shadow:0 0 0 2px var(--cc)}
.cll small{position:absolute;left:calc(50% + 34px);font:800 14px/20px F2}.cll .up{color:#3d8a4c}.cll .dn{color:#c04a3c}.n .cll .up{color:#8fd49b}.n .cll .dn{color:#f29a8c}
.cnr{display:flex;flex-wrap:wrap;gap:1px 14px;margin-top:4px;font:500 14px/20px F2;color:var(--mu)}.cnr>span{white-space:nowrap}.cnr b{font:700 14.5px/20px F2;color:var(--ink)}
.csl .crp{display:flex;align-items:center;gap:6px;margin-left:auto;height:26px;padding:0 10px 0 9px;border-radius:13px;background:var(--sl);font:600 13.5px/18px F2;color:var(--mu);white-space:nowrap;cursor:pointer}.crp+u{margin-left:0!important}.csl .crp:hover{background:var(--hr)}.csl .crp .ski{width:20px;height:20px}.crp .ski.ch{border-radius:5px}
.cst{display:grid;grid-template-columns:32px 56px 1fr 54px;gap:0 7px;align-items:center;font:600 14.5px/24px F2;color:var(--mu)}.cst u{height:9px;border-radius:5px;background:var(--sl);overflow:hidden}.cst u i{display:block;height:100%;border-radius:5px;background:var(--cc)}.cst b{font:800 14px/24px F1;color:var(--ink)}.cst em{font-style:normal;white-space:nowrap}.cst em.hi{color:var(--ink);font-weight:800}.cxs{display:flex;gap:16px;font:600 14.5px/24px F2;color:var(--mu);white-space:nowrap}
"""

JS = """
// Classes. Two tabs: one island with every kind of fight, or one kind of fight across all islands. Tap a playstyle to open it.
const D = @DATA, ONE = @ONE, ISL = @ISL, CAP = @CAP, SK = @USED, OWN = @OWN, QUAL = @QUAL, GL = @GLOS, F = ['Overall', 'Map', 'Bosses', 'Events', 'Dungeons', 'Arena'], ST = ['ATK', 'HP', 'DEF', 'SPD'];
const pc = v => '+' + (+v.toFixed(1)) + '%';
// a letter comes from the score itself: 100 is the best playstyle of that fight on that island, so two that do equally well get the same letter
const tier = v => v == null ? null : v >= 90 ? 'S' : v >= 80 ? 'A' : v >= 70 ? 'B' : v >= 45 ? 'C' : 'F';
const score = (w, i, f) => { const s = w.s[i]; return !s || s[0] == null || f > 3 ? null : f ? s[f - 1] : Math.round((s[0] + s[1] + s[2]) / 3); };
const icon = id => { const j = id < 0 ? SK.length - id - 1 : SK.findIndex(x => x[0] === id), h = Math.ceil((SK.length + 32) / 10); return `background-position:${j % 10 * 100 / 9}% ${Math.floor(j / 10) * 100 / (h - 1)}%`; };
// a description in pieces (a word the game explains is underlined), and those words with the game's own explanation
const read = t => t.split(/(\ue000[^\ue002]*\ue002)/).filter(Boolean).map(x => x[0] === '\ue000' ? { t: x.slice(1).split('\ue001')[0], u: true, p: false } : { t: x, u: false, p: true });
const glos = t => [...new Set([...t.matchAll(/\ue001(\\d+)/g)].map(x => +x[1]))].map(k => ({ n: GL[k][0], w: GL[k][1] }));
// What the class is like, in one line a player would say, chosen by its stats. Why the set works comes with the set (works() in p_class.py)
function about(L, d, i) {
  const r = (d.p[i] || d.p[0])[0], O = L.filter(q => q !== d).map(q => (q.p[i] || q.p[0])[0]), top = k => O.every(v => v[k] < r[k]), low = k => O.every(v => v[k] >= r[k]), second = k => O.filter(v => v[k] > r[k]).length === 1, me = 'The ' + d.k[i];
  if (top(0)) return me + ' hits harder than anyone' + (low(1) || low(2) ? ', but cannot take many hits.' : '.');
  if (top(3)) return me + ' is very fast' + (second(0) ? ' and hits hard' : '') + ', but cannot take many hits.';
  if (top(2)) return me + ' can take a real beating, but ' + (O.every(v => v[3] > r[3]) ? 'is slow and ' : '') + 'does not hit as hard.';
  if (top(1)) return me + ' has HP to spare and is the best healer, but it is not the hardest hitter.';
  return me + ' does a bit of everything and is the best healer.';
}
// EXAMPLE score of a set you made yourself: the listed playstyle of your class it looks most like, less for every skill that differs. The engine will really run it
const guess = (m, d, i, f) => { if (!i || m.s.flat().includes(0) || m.s.flat().some(x => { const q = d.q.find(q => q[0] === x); return !q || q[1] > i; }) || f > 3) return null; if (!f) { const L = [1, 2, 3].map(q => guess(m, d, i, q)); return L.includes(null) ? null : Math.round((L[0] + L[1] + L[2]) / 3); }
  const L = d.w.filter(w => w.b[i] && score(w, i, f) != null).map(w => { const [T, C] = w.b[i][0][f - 1], h = [T, C].flat().filter(([x]) => m.s.flat().includes(x)).length; return score(w, i, f) * (.5 + h / 16); }); return L.length ? Math.round(Math.max(...L)) : null; };
const LSN = () => { try { const v = JSON.parse(localStorage.getItem('sxs.skills.no')); return Array.isArray(v) ? v : []; } catch { return []; } };
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { v: 0, i: 2, f: 0, o: '', t: 1, w: 0, a: '', d: '', my: [], sl: '0-0', kf: 0, vs: null, hv: 0, all: false, an: 0, un: null, ip: false, cp: false, ask: false, no: LSN(), ml: 0, sh: 0 }; }
  renderVals() {
    const s = this.state, set = o => () => this.setState(o), V = {}, isl = !s.v, L = isl && s.i === 0 ? ONE : D, i = !isl && s.i === 0 ? 1 : s.i;
    V.tabs = [['My skills', 2], ['Tier list', 0], ['Across islands', 1]].map(([n, v]) => ({ n, c: 'tb' + (s.v === v ? ' on' : ''), on: String(s.v === v), go: set({ v }) })); V.one = s.v !== 1; V.ax = s.v === 1; V.tier = s.v !== 2; V.sk = s.v === 2; V.m = s.v === 2 ? this.skills() : {};
    V.isl = ISL.map((n, k) => ({ n, im: 'im ki' + k, sel: s.i === k, lv: k ? `Level ${CAP[k - 1]}+` : 'From the start', c: 'ic' + (s.i === k ? ' on' : ''), go: () => { const T = document.querySelector('.ctb'), o = this.state.o, keep = o && (k === 0) === (this.state.i === 0); if (T && !keep) T.scrollTop = 0; this.setState({ i: k, o: keep ? o : o && '0-0', w: 0, a: '', d: '' }); if (keep) setTimeout(() => this.see(), 60); } }));
    V.fi = F.map((n, f) => ({ n, on: String(s.f === f), c: (s.f === f ? 'on' : '') + (f > 3 ? ' off' : ''), go: set({ f }) }));
    V.g = isl ? '--g:minmax(0,1fr) repeat(6,150px)' : '--g:minmax(0,1fr) repeat(8,112px)'; V.cols = isl ? F.map((n, f) => ({ n, c: '' })) : ISL.map((n, k) => ({ n, c: '' }));
    V.blocks = L.map((d, l) => { const W = d.w.filter(w => !isl || w.b[i]), op = !isl ? -1 : d.w.findIndex((w, k) => s.o === l + '-' + k && W.includes(w) && w.b[i]), D0 = op >= 0 ? this.open(L, d, d.w[op], i) : null;
      return { st: `--cc:${d.c}`, pic: `background-position-x:${d.a * 100 / 3}%`, n: isl ? d.k[i] : d.n, sub: isl && i > 1 ? d.n + ' line' : '', hasS: isl && i > 1,
        rows: d.w.map((w, k) => { const id = l + '-' + k, on = op === k, b = w.b[i] || w.b[i + 1], show = z => { this.setState({ v: 0, i: z, o: id, w: 0, a: '', d: '' }); setTimeout(() => this.see(), 60); }, flip = () => on ? this.setState({ o: '' }) : show(isl || w.b[i] ? i : i + 1); const cell = (v, x) => ({ t: tier(v) || '', lt: 'lt' + (tier(v) || ''), v: v == null ? '–' : String(v), has: v != null, c: 'cll' + (v == null ? ' no' : '') + (x.co ? ' co' : '') + (x.pk ? ' pk' : ''), go: x.go, tip: x.tip });
          return { n: `${w.n} ${isl ? d.k[i] : d.n}`, ic: icon(b[1].find(z => b[0][0][0].some(q => q[0] === z)) || b[0][0][0][0][0]), c: 'crw' + (on ? ' on' : ''), on, ex: String(on), go: flip,
            cells: isl ? F.map((n, f) => cell(score(w, i, f), { go: e => { if (on) { e.stopPropagation(); if (f) this.setState({ t: f, w: 0, a: '', d: '' }); } else if (f) this.setState({ t: f }); }, pk: on && s.t === f, tip: score(w, i, f) == null ? 'Not tested yet' : `${n}: ${score(w, i, f)} out of 100` })) : ISL.map((n, z) => cell(score(w, z, s.f), { tip: score(w, z, s.f) == null ? 'Not tested yet' : `${d.k[z]} on ${n}: ${score(w, z, s.f)} out of 100`, go: e => { e.stopPropagation(); if (z && w.b[z]) show(z); } })),
            d: on ? D0 : {} }; }).filter((_, k) => W.includes(d.w[k])) }; });
    const mine = s.my;
    V.my = mine.map((m, k) => { const d = D.find(q => q.a === m.l), on = isl && s.o === 'm' + k, id = 'm' + k; const c1 = (z, f) => { const v = guess(m, d, z, f); return { t: tier(v) || '', lt: 'lt' + (tier(v) || ''), has: v != null, v: v == null ? '–' : String(v), c: 'cll' + (v == null ? ' no' : ''), tip: v == null ? m.s.flat().includes(0) ? 'Fill all eight places first' : 'Not tested yet' : v < 45 ? `${v} out of 100, does not clear the content` : `${v} out of 100` }; };
      const z0 = m.ic || m.s.flat().find(x => x); return { ico: e => { e.stopPropagation(); this.setState({ ip: !this.state.ip }); }, icx: String(!!s.ip), n: m.n, off: !on, nm: e => { const v = e.target.value.slice(0, 22); this.setState({ my: this.state.my.map((q, j) => j === k ? { ...q, n: v } : q) }); }, nb: () => { if (!this.state.my[k].n.trim()) this.setState({ my: this.state.my.map((q, j) => j === k ? { ...q, n: 'My ' + d.k[i] } : q) }); }, nk: e => { if (e.key === 'Enter' || e.key === 'Escape') e.target.blur(); }, hold: e => e.stopPropagation(), st: `--cc:${d.c}`, ic: z0 ? icon(z0) : 'opacity:.25;background:currentColor', c: 'crw' + (on ? ' on' : ''), on, ex: String(on), go: () => { this.setState({ o: on ? '' : id, v: 0, sl: '0-0', kf: 0, hv: 0, ip: false, ask: false }); if (!on) setTimeout(() => this.see(), 60); }, cells: isl ? F.map((_, f) => c1(i, f)) : ISL.map((_, z) => c1(z, s.f)), d: on ? this.mine(m, k, d, i) : {} }; });
    // ... each class block ends with your builds of that class and a row to make one; the first island has no own builds
    const own = !isl || i > 0; V.blocks.forEach((b, l) => { const d = L[l], un = s.un && s.un.m.l === d.a; b.my = own ? V.my.filter((_, k) => mine[k].l === d.a) : [];
      b.mk = isl && i > 0 && (b.my.length < 4 || un); b.canN = b.my.length < 4; b.mkN = () => this.add(d.a, null, i); b.und = !!un; b.undT = un ? `${s.un.m.n} is deleted` : '';
      b.undo = () => { const M = [...this.state.my]; M.splice(s.un.k, 0, s.un.m); this.setState({ my: M, o: 'm' + s.un.k, un: null, hv: 0 }); }; });
    return V;
  }
  // bring the open build into view
  see() { const e = document.querySelector('.crw.on'), T = document.querySelector('.ctb'); if (!e || !T) return; const c = e.nextElementSibling.getBoundingClientRect(), t = T.getBoundingClientRect(), a = e.getBoundingClientRect(); if (a.top < t.top + 36) T.scrollTop -= t.top + 36 - a.top; else if (c.bottom > t.bottom - 16) T.scrollTop += Math.min(c.bottom - t.bottom + 16, a.top - t.top - 36); }
  // a new build: a copy of a listed set, or eight empty places
  add(l, set, i, from) { const s = this.state, d = D.find(q => q.a === l); if (s.my.filter(m => m.l === l).length > 3) return; const n0 = from ? 'My ' + from : 'My ' + d.k[i], c = s.my.filter(m => m.n.replace(/ [0-9]$/, '') === n0).length; this.setState({ my: [...s.my, { l, n: n0 + (c ? ' ' + (c + 1) : ''), s: set || [[0, 0, 0, 0], [0, 0, 0, 0]], b: from || '' }], un: null, o: 'm' + s.my.length, sl: '0-0', kf: 0, hv: 0, d: '', ip: false, ask: false }); setTimeout(() => this.see(), 60); }
  mine(m, k, d, i) {
    const s = this.state, [a, b] = s.sl.split('-').map(Number), at = a * 4 + b, S = m.s.flat(), sk = id => SK.find(q => q[0] === id), ch = m => m ? ' ch' : '';
    const save = (S, o) => this.setState({ my: s.my.map((q, j) => j === k ? { ...q, s: [S.slice(0, 4), S.slice(4)] } : q), hv: 0, ...o });
    // put a skill in a place; when it already stood somewhere else in the set, the two change places
    const place = (x, to) => { const N = [...S], j = N.indexOf(x); if (j >= 0) N[j] = N[to]; N[to] = x; const nx = !S[to] && j < 0 ? [0, 1, 2, 3, 4, 5, 6, 7].map(q => (q + (to > 3 ? 4 : 0)) % 8).find(q => !N[q]) : to; save(N, { sl: (nx > 3 ? 1 : 0) + '-' + (nx ?? to) % 4, kf: (nx > 3) === (to > 3) ? s.kf : 0 }); };
    const pickIc = x => this.setState({ my: s.my.map((q, j) => j === k ? { ...q, ic: x } : q), ip: false });
    const out = j => save(S.map((x, q) => q === j ? 0 : x), { sl: (j > 3 ? 1 : 0) + '-' + j % 4 }), tap = f => () => { if (!this.dg) f(); }, drag = x => x ? e => this.drag(e, x, S.indexOf(x), place, out) : () => {};
    const pool = d.q.filter(([x, z]) => z <= i && (x >= 10500) === !!a).map(([x]) => sk(x)), KN = a ? [[0, 'All'], [6, 'Damage'], [7, 'Crits'], [8, 'Elements'], [3, 'Summons'], [4, 'Healing'], [9, 'Defense'], [10, 'Speed']] : [[0, 'All'], [1, 'AoE'], [2, 'Single target'], [3, 'Summons'], [4, 'Heals and shields'], [5, 'Boosts']], has = g => !g || pool.some(q => q[4] === g), now = sk(s.hv || S[at]), nid = now ? now[0] : 0, inS = S.indexOf(nid), free = [0, 1, 2, 3].map(q => q + a * 4).find(q => !S[q]), to = free ?? at;
    const cells = g => F.map((n, f) => { const v = g(f); return { t: tier(v) || '', lt: 'lt' + (tier(v) || ''), has: v != null, v: v == null ? '–' : String(v), c: 'cll' + (v == null ? ' no' : '') }; });
    // every build of this island and yours in one ranking
    const rank = [...this.rival(m, i, k), { n: m.n, ic: m.ic || S.find(x => x), s: f => guess(m, d, i, f), me: 1 }].map(r => ({ ...r, o: r.s(0) })).sort((x, y) => (y.o ?? -1) - (x.o ?? -1)).map((r, n) => ({ n: r.n, no: r.o == null ? '' : n + 1, c: 'cvr cva' + (r.me ? ' me' : ''), st: r.ic ? icon(r.ic) : 'opacity:.25;background:currentColor', cells: cells(r.s) }));
    return { rank,
      ip: !!s.ip, isk: [...new Set(S.filter(x => x))].map(x => ({ n: sk(x)[1], st: icon(x), c: m.ic === x ? 'on' : '', on: String(m.ic === x), go: () => pickIc(x) })), iem: d.k.slice(0, i + 1).map((n, z) => ({ n, st: icon(-(m.l * 8 + z + 1)), c: m.ic === -(m.l * 8 + z + 1) ? 'on' : '', on: String(m.ic === -(m.l * 8 + z + 1)), go: () => pickIc(-(m.l * 8 + z + 1)) })),
      ask: !!s.ask, noask: !s.ask, askG: () => this.setState({ ask: true }), keep: () => this.setState({ ask: false }),
      del: () => this.setState({ my: s.my.filter((_, j) => j !== k), o: '', ask: false, un: { m, k } }),
      sets: [0, 1].map(t => ({ n: t ? 'Charms' : 'Techniques, in casting order', c: 'cbx' + ch(t), L: m.s[t].map((x, u) => ({ hasNo: !t, no: u + 1, n: x ? sk(x)[1] : 'Empty', st: x ? icon(x) : '', c: 'ski bg' + ch(t) + (x ? this.has(x) ? '' : ' gr' : ' em'), rc: 'csl' + (a === t && b === u ? ' at' : '') + (x ? '' : ' nil'), on: String(a === t && b === u), dn: drag(x), go: tap(() => this.setState({ sl: t + '-' + u, kf: a === t ? s.kf : 0, hv: 0 })) })) })),
      now: !!now, nn: now ? now[1] : '', nt: now ? read(now[2]) : [], ng: now ? glos(now[2]) : [], nm: now ? now[5] : '', act: !now ? '' : inS >= 0 ? 'Take out ' + now[1] : S[to] ? `Replace ${sk(S[to])[1]} with ${now[1]}` : 'Add ' + now[1], actG: () => inS >= 0 ? out(inS) : place(nid, to), actC: 'cac' + (inS >= 0 ? ' ot' : ''), ni: now ? icon(now[0]) : '', nc: 'ski bg' + ch(now && now[0] >= 10500), nv: (now && now[3] && now[3][i] || []).map(([a, b]) => ({ a, b })),
      typ: ['Techniques', 'Charms'].map((n, t) => ({ n, c: a === t ? 'on' : '', on: String(a === t), go: () => { const e = m.s[t].indexOf(0); if (a !== t) this.setState({ sl: t + '-' + Math.max(0, e), kf: 0, hv: 0 }); } })),
      kinds: KN.filter(q => has(q[0])).map(([g, n]) => ({ n, c: s.kf === g ? 'on' : '', on: String(s.kf === g), go: () => this.setState({ kf: g }) })),
      pg: d.k.slice(0, i + 1).map((n, z) => ({ n, st: icon(-(m.l * 8 + z + 1)), L: pool.filter(q => d.q.find(y => y[0] === q[0])[1] === z && (!s.kf || q[4] === s.kf)).sort((x, y) => x[1] < y[1] ? -1 : 1).map(q => { const me = nid === q[0], els = S.includes(q[0]); return { n: q[1], st: icon(q[0]), c: 'cpk' + (me ? ' on' : '') + (els ? ' us' : '') + (this.has(q[0]) ? '' : ' no'), ic: 'ski' + ch(a), on: String(me), dn: drag(q[0]), go: tap(() => { const t = Date.now(), twice = this.lt && this.lt[0] === q[0] && t - this.lt[1] < 450; this.lt = twice ? null : [q[0], t]; if (els) this.setState({ sl: a + '-' + S.indexOf(q[0]) % 4, hv: 0 }); else if (twice && free !== undefined) place(q[0], free); else this.setState({ hv: q[0] }); }) }; }) })).filter(g => g.L.length).reverse() };
  }
  // what your build is ranked among: every listed playstyle of the island and your other builds
  rival(m, i, k) { return [...D.flatMap(q => q.w.filter(w => w.b[i]).map(w => ({ n: `${w.n} ${q.k[i]}`, ic: w.b[i][1].find(z => w.b[i][0][0][0].some(q => q[0] === z)) || w.b[i][0][0][0][0][0], s: f => score(w, i, f) }))), ...this.state.my.filter((_, j) => j !== k).map(q => { const d = D.find(z => z.a === q.l); return { n: q.n, ic: q.ic || q.s.flat().find(x => x), s: f => guess(q, d, i, f) }; })]; }
  // drag a skill: onto a place it goes in, off your set it comes out. Techniques only fit Techniques, Charms only Charms
  drag(ev, x, from, place, out) {
    if (ev.button) return; const x0 = ev.clientX, y0 = ev.clientY, el = ev.currentTarget.querySelector('.ski'), P = document.querySelector('.clp'), all = [...document.querySelectorAll('.cmy .csl')], ok = q => q > 3 === x >= 10500; let to = -1, R, k; this.dg = false;
    const mv = e => { if (!this.gh) { if (Math.hypot(e.clientX - x0, e.clientY - y0) < 6) return; R = P.getBoundingClientRect(); k = R.width / P.offsetWidth; this.gh = el.cloneNode(); this.gh.classList.add('cgh'); P.appendChild(this.gh); P.classList.add('drg'); all.forEach((q, j) => ok(j) && q.classList.add('fit')); }
      e.preventDefault(); this.gh.style.left = (e.clientX - R.left) / k + 'px'; this.gh.style.top = (e.clientY - R.top) / k + 'px';
      const n = all.findIndex((q, j) => { const r = q.getBoundingClientRect(); return ok(j) && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom; }); if (n !== to) { all[to] && all[to].classList.remove('ovr'); all[n] && all[n].classList.add('ovr'); to = n; } };
    const end = e => { removeEventListener('pointermove', mv); removeEventListener('pointerup', end); removeEventListener('pointercancel', end); if (!this.gh) return; this.gh.remove(); this.gh = null; P.classList.remove('drg'); all.forEach(q => q.classList.remove('fit', 'ovr')); this.dg = true; setTimeout(() => { this.dg = false; }, 0); if (e.type === 'pointercancel') return;
      if (to >= 0) { if (to !== from) place(x, to); return; } const b = document.querySelector('.cmy .cse').getBoundingClientRect(), away = e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom; if (from >= 0 && away && ev.type && el.closest('.csl, .cpk').matches('.csl')) out(from); };
    addEventListener('pointermove', mv); addEventListener('pointerup', end); addEventListener('pointercancel', end);
  }
  // you have every skill until you say otherwise
  has(x) { return !this.state.no.includes(x); }
  // learned or not for these skills, all at once
  learn(L, on) { this.setState(s => { const no = on ? s.no.filter(q => !L.includes(q)) : [...new Set([...s.no, ...L])]; try { localStorage.setItem('sxs.skills.no', JSON.stringify(no)); } catch {} return { no }; }); }
  // My skills: every skill your class has by this island, newest class on top. One click switches it; hold and drag to switch a row of them
  skills() {
    const s = this.state, d = D.find(q => q.a === s.ml), i = s.i, sk = id => SK.find(q => q[0] === id), mine = d.q.filter(([, z]) => z <= i), name = x => sk(x)[1];
    const ring = (x, on) => { const [q, n] = on && OWN[x] ? OWN[x] : [QUAL[x], 0]; return { rc: 'mrg qr' + q, sts: [...Array(n)].map((_, k) => 'sta qs' + q + ' a' + n + '_' + k) }; };
    const tile = x => { const on = this.has(x), flip = () => this.learn([x], !on); return { n: name(x), st: icon(x), ...ring(x, on), c: 'mk' + (on ? '' : ' off') + (x >= 10500 ? ' ch' : ''), on: String(on),
      over: () => { if (this.paint != null) this.learn([x], this.paint); this.setState({ sh: x }); },
      dn: e => { this.mouse = e.pointerType === 'mouse' && !e.button; if (!this.mouse) return; this.paint = !on; flip(); this.setState({ sh: x }); const up = () => { this.paint = null; removeEventListener('pointerup', up); }; addEventListener('pointerup', up); },
      go: e => { if (e.detail === 0 || !this.mouse) { flip(); this.setState({ sh: x }); } this.mouse = false; } }; };
    const steps = d.k.slice(0, i + 1).map((n, z) => { const L = mine.filter(q => q[1] === z).map(q => q[0]).sort((a, b) => name(a) < name(b) ? -1 : 1), k = L.filter(x => this.has(x)).length;
      return { n, em: icon(-(d.a * 8 + z + 1)), k: `${k} of ${L.length}`, all: () => this.learn(L, true), none: () => this.learn(L, false), allC: k === L.length ? 'on' : '', noneC: k ? '' : 'on', T: L.filter(x => x < 10500).map(tile), C: L.filter(x => x >= 10500).map(tile) }; }).filter(q => q.T.length + q.C.length).reverse();
    const x = mine.some(q => q[0] === s.sh) ? s.sh : mine.length ? mine[mine.length - 1][0] : 0, y = x && sk(x);
    return { lines: D.map(q => ({ n: q.k[i], st: icon(-(q.a * 8 + i + 1)), c: q.a === s.ml ? 'on' : '', on: String(q.a === s.ml), cc: `--cc:${q.c}`, go: () => this.setState({ ml: q.a, sh: 0 }) })),
      st: `--cc:${d.c}`, count: `${mine.filter(q => this.has(q[0])).length} of ${mine.length}`, steps,
      now: !!y, nn: y ? y[1] : '', ni: y ? icon(x) : '', nc: 'ski bg' + (x >= 10500 ? ' ch' : ''), nm: y ? y[5] : '', nt: y ? read(y[2]) : [], ng: y ? glos(y[2]) : [], nv: (y && y[3] && y[3][i] || []).map(([a, b]) => ({ a, b })), has: y && this.has(x) ? 'Learned' : 'Not learned', hc: 'mpl' + (y && this.has(x) ? '' : ' off'), hon: String(!!y && this.has(x)), flip: () => this.learn([x], !this.has(x)) };
  }
  // a listed set as you can run it: [skill to run, the one the set really wants or 0]. For one you do not have, the stand-in the set names, else the newest of your class that does the same kind of thing
  fit(d, i, set, alt) {
    const Q = D.find(q => q.a === d.a).q, kd = x => SK.find(q => q[0] === x)[4], W = set.slice(0, 2).map((t, m) => t.map(([z, nx], j) => alt && alt[0] === m && alt[1] === j ? [alt[2], 0] : [nx || z, nx ? z : 0])), taken = new Set(W.flat().map(q => q[0]));
    return W.map(t => t.map(([w, z]) => { if (this.has(w)) return [w, 0]; let r = z && this.has(z) && !taken.has(z) ? z : 0;
      if (!r) r = (Q.filter(([x, zz]) => zz <= i && (x >= 10500) === (w >= 10500) && this.has(x) && !taken.has(x)).sort((a, b) => (kd(a[0]) !== kd(w)) - (kd(b[0]) !== kd(w)) || b[1] - a[1])[0] || [0])[0];
      taken.add(r); return r ? [r, w] : [w, 0]; }));
  }
  open(L, d, w, i) {
    const [r, x] = d.p[i] || d.p[0], P = L.map(q => (q.p[i] || q.p[0])[0]), mx = Math.max(...P.flat()), s = this.state, B = w.b[i][0], [, , wk, V] = B[s.t - 1], alt = V[s.w - 1], N = P.length, pl = k => { const up = P.filter(q => q[k] > r[k]).length, eq = P.filter(q => q[k] === r[k]).length; return up === 0 ? 'Highest' : up + eq === N ? 'Lowest' : up === 1 ? '2nd' : '3rd'; };
    const sk = id => SK.find(q => q[0] === id), ch = m => m ? ' ch' : '';
    const tabs = B.map((q, f) => ({ c: f + 1 === s.t ? 'on' : '', on: String(f + 1 === s.t), n: F[f + 1] + ' set', go: () => this.setState({ t: f + 1, w: 0, a: '', d: '' }), L: this.fit(d, i, q).flatMap((t, m) => t.map(([z]) => ({ st: icon(z), c: 'ski' + ch(m) + (this.has(z) ? '' : ' gr'), n: sk(z)[1] }))) }));
    const E = this.fit(d, i, B[s.t - 1], alt), E0 = this.fit(d, i, B[s.t - 1]);
    const vars = [{ n: 'Main set', c: alt ? '' : 'on', on: String(!alt), has: false, st: '', ic: '', go: () => this.setState({ w: 0, a: '', d: '' }) }, ...V.map(([m, , z, u], k) => ({ n: 'With ' + sk(z)[1], c: s.w === k + 1 ? 'on' : '', on: String(s.w === k + 1), has: true, st: icon(z), ic: 'ski' + ch(m) + (this.has(z) ? '' : ' gr'), go: () => this.setState({ w: k + 1, a: '', d: '' }) }))];
    const part = m => ({ n: m ? 'Charms' : 'Techniques', c: 'cbx' + ch(m), L: E[m].map(([z, o], j) => { const id = m + '-' + j, sw = alt && alt[0] === m && alt[1] === j, rd = s.a === id && o, x = rd ? o : z, y = rd ? z : o, want = o || z, [, n, t, v, , mt] = sk(x); return { n, t: read(t), g: glos(t), mt, st: icon(x), c: 'ski bg' + ch(m) + (sw ? ' nw' : '') + (this.has(x) ? '' : ' gr'), v: (v && v[i] || []).map(([a, b]) => ({ a, b })), hasV: !!(v && v[i]), has: !!o, w: rd ? 'Until then' : 'Replace with', an: y ? sk(y)[1] : '', ai: y ? icon(y) : '', ac: 'ski' + ch(m) + (y && !this.has(y) ? ' gr' : ''), go: e => { e.stopPropagation(); this.setState({ a: rd ? '' : id, d: id }); }, op: s.d === id, ex: String(s.d === id), rc: 'csl' + (s.d === id ? ' op' : ''), tog: () => this.setState({ d: s.d === id ? '' : id, a: s.d === id && s.a === id ? '' : s.a }) }; }) });
    return { say: about(L, d, i), wk: wk.split('*').map((t, k) => ({ t, b: k % 2 === 1, p: k % 2 === 0 })), hasW: !!wk, stats: ST.map((n, k) => ({ n, v: pc(r[k]), w: `width:${r[k] / mx * 100}%`, p: pl(k), pc: pl(k) === 'Highest' ? 'hi' : '' })), ext: ['Block avoidance', 'Crit avoidance', 'Healing', 'Crit Rate', 'Block Rate'].map((n, k) => ({ n, v: pc(x[k]) })).filter((_, k) => x[k]).map(q => ({ t: q.n + ' ' + q.v })), sets: [part(0), part(1)], tabs, vars, hasA: !!alt, own: this.state.my.length < 4 && i > 0, mk: () => this.add(d.a, E.map(t => t.map(([x]) => x)), i, `${w.n} ${d.k[i]}`), inst: alt ? 'instead of ' + sk(E0[alt[0]][alt[1]][0])[1] : '' };
  }
}
"""


def board(th='', view=0):
    D, one, isl, cap, used, glos = data(); sheets(used); js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    each = lambda l, a, h: f'<sc-for list="{{{{{l}}}}}" as="{a}">{h}</sc-for>'; when = lambda c, h: f'<sc-if value="{{{{{c}}}}}">{h}</sc-if>'
    bar = ('<div class="sbar"><div><a class="hm" href="#" aria-label="Back to the home">' + HOME + '</a><a class="tb" href="#" aria-label="Prayer">Prayer</a>' + each('tabs', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}}</button>') + '<span class="exm">Scores and sets are examples for now</span></div><div>'
           + when('one', each('isl', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i>' + when('x.sel', '<span>{{x.n}}<small>{{x.lv}}</small></span>') + '</button>')) + when('ax', '<div class="fx">' + each('fi', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}}</button>') + '</div>') + '</div></div>')
    SAY = lambda m, t: '<div class="cme">{{' + m + '}}</div><p>' + each(t, 'w', when('w.p', '{{w.t}}') + when('w.u', '<u>{{w.t}}</u>')) + '</p>'
    GLO = lambda g: '<div class="cgl">' + each(g, 'w', '<p><b>{{w.n}}</b> {{w.w}}</p>') + '</div>'
    PEN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M4 20l1-4.5L16.5 4 20 7.500 8.500 19z"/></svg>'
    det = ('<div class="cdt"><div class="cab"><p>{{r.d.say}}</p>' + when('r.d.hasW', '<p>' + each('r.d.wk', 'y', when('y.p', '{{y.t}}') + when('y.b', '<b>{{y.t}}</b>')) + '</p>') + '<h3>Class stats</h3>' + each('r.d.stats', 'y', '<div class="cst"><span>{{y.n}}</span><b>{{y.v}}</b><u><i style="{{y.w}}"></i></u><em class="{{y.pc}}">{{y.p}}</em></div>') + '<div class="cxs">' + each('r.d.ext', 'y', '<span>{{y.t}}</span>') + '</div></div>'
           '<div class="cgr"><div class="csw"><span><i style="font-style:normal">Techniques</i><i style="font-style:normal">Charms</i></span>' + each('r.d.tabs', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" aria-pressed="{{y.on}}" aria-label="{{y.n}}">' + each('y.L', 'z', '<i class="{{z.c}}" style="{{z.st}}" title="{{z.n}}"></i>') + '</button>') + '</div>'
           '<div class="cvs">' + each('r.d.vars', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" aria-pressed="{{y.on}}">' + when('y.has', '<i class="{{y.ic}}" style="{{y.st}}"></i>') + '{{y.n}}</button>') + when('r.d.hasA', '<em>{{r.d.inst}}</em>') + when('r.d.own', '<button class="cmk" onClick="{{r.d.mk}}">Customize</button>') + '</div>'
           '<div class="cse">' + each('r.d.sets', 'q', '<div class="{{q.c}}"><h3>{{q.n}}</h3>' + each('q.L', 'y', '<div class="{{y.rc}}"><div class="cln" onClick="{{y.tog}}" role="button" aria-expanded="{{y.ex}}"><i class="{{y.c}}" style="{{y.st}}"></i><b>{{y.n}}</b>'
           + when('y.has', '<button class="crp" onClick="{{y.go}}">{{y.w}}<i class="{{y.ac}}" style="{{y.ai}}"></i>{{y.an}}</button>') + '<u></u></div>' + when('y.op', '<div class="cds">' + SAY('y.mt', 'y.t')
           + when('y.hasV', '<div class="cnr">' + each('y.v', 'z', '<span>{{z.a}} <b>{{z.b}}</b></span>') + '</div>') + GLO('y.g') + '</div>') + '</div>') + '</div>') + '</div></div></div>')
    row = lambda l: each(l, 'x', '<span class="{{x.c}}">' + when('x.has', '<em class="{{x.lt}}">{{x.t}}</em>') + '<span>{{x.v}}</span></span>')
    own = (when('r.d.ip', '<div class="cip">' + each('r.d.isk', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" aria-pressed="{{y.on}}" title="{{y.n}}" aria-label="{{y.n}}"><i class="ski" style="{{y.st}}"></i></button>') + '<s></s>' + each('r.d.iem', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" aria-pressed="{{y.on}}" title="{{y.n}}" aria-label="{{y.n}}"><i class="ski" style="{{y.st}}"></i></button>') + '</div>') +
           '<div class="cdt cmy"><div class="cab"><div class="cnw">' + when('r.d.now', '<div class="cnh"><i class="{{r.d.nc}}" style="{{r.d.ni}}"></i><b>{{r.d.nn}}</b></div>' + SAY('r.d.nm', 'r.d.nt') + '<div class="cnr">' + each('r.d.nv', 'z', '<span>{{z.a}} <b>{{z.b}}</b></span>') + '</div>' + GLO('r.d.ng')) + '</div>' + when('r.d.now', '<button class="{{r.d.actC}}" onClick="{{r.d.actG}}">{{r.d.act}}</button>') + '</div>'
           '<div class="cgr"><div class="cse">' + each('r.d.sets', 'q', '<div class="{{q.c}}"><h3>{{q.n}}</h3><div class="cfr">' + each('q.L', 'y', '<button class="{{y.rc}}" onClick="{{y.go}}" onPointerDown="{{y.dn}}" aria-pressed="{{y.on}}">' + when('y.hasNo', '<small>{{y.no}}</small>') + '<i class="{{y.c}}" style="{{y.st}}"></i><b>{{y.n}}</b></button>') + '</div></div>') + '</div>'
           '<div class="cpb"><div class="ckn"><div class="cty">' + each('r.d.typ', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" aria-pressed="{{y.on}}">{{y.n}}</button>') + '</div>' + each('r.d.kinds', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" aria-pressed="{{y.on}}">{{y.n}}</button>') + '</div><div class="cpl">' + each('r.d.pg', 'g', '<h4><i class="ski" style="{{g.st}}"></i>{{g.n}}</h4><div class="cpg">' + each('g.L', 'y', '<button class="{{y.c}}" onClick="{{y.go}}" onPointerDown="{{y.dn}}" aria-pressed="{{y.on}}"><i class="{{y.ic}}" style="{{y.st}}"></i><span>{{y.n}}</span></button>') + '</div>') + '</div></div></div></div>'
           '<div class="cvt"><h3>How it compares</h3>' + each('r.d.rank', 'y', '<div class="{{y.c}}"><div class="cvn"><em>{{y.no}}</em><i class="ski" style="{{y.st}}"></i><span>{{y.n}}</span></div>' + row('y.cells') + '</div>') + '</div>'
           '<div class="cft">' + when('r.d.ask', '<span>Delete this build?</span><button class="cdl" onClick="{{r.d.del}}">Delete</button><button class="ckp" onClick="{{r.d.keep}}">Keep</button>') + when('r.d.noask', '<button class="cdl" onClick="{{r.d.askG}}">Delete build</button>') + '</div>')
    cells = each('r.cells', 'x', '<span class="{{x.c}}" title="{{x.tip}}">' + when('x.has', '<em class="{{x.lt}}">{{x.t}}</em>') + '<span>{{x.v}}</span>' + when('x.hasG', '<small class="{{x.gc}}">{{x.g}}</small>') + '</span>')
    tab_ = ('<div class="ctb" style="{{g}}"><div class="chd"><span>Playstyle</span>' + each('cols', 'x', '<span class="{{x.c}}">{{x.n}}</span>') + '</div>' + each('blocks', 'b', '<div class="cbk" style="{{b.st}}"><div class="cwh"><i style="{{b.pic}}"></i><b>{{b.n}}' + when('b.hasS', '<small>{{b.sub}}</small>') + '</b></div><div>'
           + each('b.rows', 'r', '<div class="{{r.c}}" onClick="{{r.go}}" role="button" aria-expanded="{{r.ex}}"><span class="cnm">' + when('r.on', '<span class="cbb">‹ Back</span>') + '<i class="ski" style="{{r.ic}}"></i>{{r.n}}</span>' + each('r.cells', 'x', '<span class="{{x.c}}" onClick="{{x.go}}" title="{{x.tip}}">' + when('x.has', '<em class="{{x.lt}}">{{x.t}}</em>') + '<span>{{x.v}}</span></span>') + '</div>' + when('r.on', det)) + each('b.my', 'r', '<div class="cyr" style="{{r.st}}"><div class="{{r.c}}" onClick="{{r.go}}" role="button" aria-expanded="{{r.ex}}"><span class="cnm">' + when('r.off', '<i class="ski" style="{{r.ic}}"></i>{{r.n}}<em class="cyc">Yours</em>') + when('r.on', '<span class="cbb">‹ Back</span><button class="cic" onClick="{{r.ico}}" aria-expanded="{{r.icx}}" title="Choose an icon" aria-label="Choose an icon for this build"><i class="ski" style="{{r.ic}}"></i></button><label class="cre" onClick="{{r.hold}}" title="Rename"><input value="{{r.n}}" onChange="{{r.nm}}" onBlur="{{r.nb}}" onKeyDown="{{r.nk}}" maxlength="22" spellcheck="false" aria-label="Name of this build">' + PEN + '</label>') + '</span>' + cells + '</div>' + when('r.on', own) + '</div>') + when('b.mk', '<div class="cmkr">' + when('b.canN', '<button class="cnew" onClick="{{b.mkN}}"><b>+</b>Make your own</button>') + when('b.und', '<span>{{b.undT}}<button class="cun" onClick="{{b.undo}}">Undo</button></span>') + '</div>') + '</div></div>') + '</div>')
    c = CSS.replace('F1', F1).replace('F2', F2)
    for k, f in (('@HALL', 'wd_bg_hall.jpg'), ('@TREE', 'class_tree.webp'), ('@CARDS', 'class_faces.webp'), ('@SKILLS', f'class_{skname(used)}.webp')): c = c.replace(k, url(f))
    ki = ''.join(f'.ki{k}{{background-image:url({url(f"kit_isl_{n}.png")})}}' for k, n in enumerate((1, 2, 3, 4, 7, 9, 11, 12)))
    db = sqlite3.connect('file:' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'sxs.db').replace('\\', '/') + '?mode=ro', uri=True); qual = {k: S.QI[q] for k, q in db.execute('select ClassId, Quality from TbItemInfo where ClassId between 10000 and 10999')}; db.close()
    owned = {x: v[:2] for x, v in {**S.XT, **S.XCH}.items()}; qual = {u[0]: qual[u[0]] for u in used}
    # rarity ring and stars as the game draws them
    at = ''.join(dict.fromkeys(re.findall(r'\.a[1-3]_\d\{[^}]*\}', open(S.__file__, encoding='utf-8').read())))
    c += ('.mrg{position:relative;display:block;flex:none;width:36px;height:36px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}.clp .mk .mrg .ski{position:absolute;inset:8.5%;width:auto;height:auto;filter:none;opacity:1}'
          '.mrg>.sta{position:absolute;width:26%;height:26%;translate:-50% -50%;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}.clp .mk.off .mrg{filter:grayscale(1);opacity:.4}' + at
          + ''.join(f'.qr{i}{{background-image:url({url(f"q_ring{i}.webp")})}}.qs{i}{{background-image:url({url(f"q_star{i}.webp")})}}' for i in range(3)))
    j = JS
    for k, o in (('@OWN', owned), ('@QUAL', qual), ('@DATA', D), ('@ONE', one), ('@ISL', isl), ('@CAP', cap), ('@USED', used), ('@GLOS', glos)): j = j.replace(k, js(o))
    hov = lambda l: each(l, 'y', '<button class="{{y.c}}" onClick="{{y.go}}" onPointerDown="{{y.dn}}" onPointerEnter="{{y.over}}" aria-pressed="{{y.on}}"><span class="{{y.rc}}"><i class="ski" style="{{y.st}}"></i><sc-for list="{{y.sts}}" as="w"><i class="{{w}}"></i></sc-for></span><span>{{y.n}}</span></button>')
    mys = ('<div class="msk" style="{{m.st}}"><aside><div class="mln">' + each('m.lines', 'x', '<button class="{{x.c}}" style="{{x.cc}}" onClick="{{x.go}}" aria-pressed="{{x.on}}"><i class="ski" style="{{x.st}}"></i>{{x.n}}</button>') + '</div><p class="mct"><b>{{m.count}}</b> learned</p>'
           '<p class="mhw">Click a skill to switch it. Hold and drag to switch several.</p>' + when('m.now', '<div class="mds"><div class="cnh"><i class="{{m.nc}}" style="{{m.ni}}"></i><b>{{m.nn}}</b><button class="{{m.hc}}" onClick="{{m.flip}}" aria-pressed="{{m.hon}}">{{m.has}}</button></div>' + SAY('m.nm', 'm.nt') + '<div class="cnr">' + each('m.nv', 'z', '<span>{{z.a}} <b>{{z.b}}</b></span>') + '</div>' + GLO('m.ng') + '</div>') + '</aside>'
           '<div class="mls">' + each('m.steps', 'g', '<section><h3><i class="ski" style="{{g.em}}"></i>{{g.n}}<small>{{g.k}}</small><span><button class="{{g.allC}}" onClick="{{g.all}}">All</button><button class="{{g.noneC}}" onClick="{{g.none}}">None</button></span></h3><div><div><h4>Techniques</h4><div class="mgr">' + hov('g.T') + '</div></div><div><h4>Charms</h4><div class="mgr">' + hov('g.C') + '</div></div></div></section>') + '</div></div>')
    tab = when('tier', tab_) + when('sk', mys)
    assert 'v: 0, i: 2' in j; j = j.replace('v: 0, i: 2', f'v: {view}, i: 2')
    return f'<style>{tiers.CSS}.im{{display:inline-block;background-size:cover}}{ki}{c}</style><div class="clp sh {"n" if th else ""}"><div class="clt"></div>{bar}{tab}</div><!--SCRIPT-->' + j.strip()


BOARDS = [(f'{p}_Page_{s}.dc.html', f'{n} · {t}', (lambda th=th, v=v: board(th, v)), 1440, 900) for p, n, v in (('Classes', 'Classes', 0), ('Skills', 'My skills', 2)) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))]
