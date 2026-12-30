//! One against one (engine_rules.mjs runDuel, same order of operations). Two fights on one grid, one for each character, running the same Technique
//! logic. In each, the other character stands as unit 1 and mirrors the real one. Hits on it go to the real one, statuses put on it are put on the real
//! one, and Burn, damage over time and control tick on it before that character's turn. Left out, because only one side sees them: summoned units,
//! clones and ground effects do not block or take hits for their owner.
use super::*;

/// ASSUMED: grids between the two at the start (the arena maps' spawn points are not read yet)
pub const DUEL_GAP: i32 = 4;

/// numbers only player-against-player fights use (rules.pvp)
#[derive(Default)]
pub struct PvpRules { pub balance: HashMap<String, f64>, pub avg_rank: Vec<(i32, i32)>, pub rank_curve: Vec<f64>, pub min_survival: f64 }

/// what a character's reaction throws back while it is being hit: applied to the attacker afterwards
pub enum Thrown { Hit(f64), Status(Rc<BuffDef>) }

/// one side of a duel: its own model (stats of that character), Techniques, Charms and rank number (for the balance value)
pub struct Duelist<'m> { pub m: &'m Model, pub order: Vec<i32>, pub charms: Vec<i32>, pub rank: i32 }

#[derive(Debug, Clone, PartialEq)]
pub struct DuelResult { pub winner: i32, pub turns: i32, pub scale: f64, pub dealt: [f64; 2], pub hp: [f64; 2], pub max: [f64; 2] }

/// the start places of both sides: (x, y, facing)
fn starts(a: &Model, gap: i32) -> [(i32, i32, usize); 2] {
    let (p, f) = (a.player_pos, FACES[a.player_face]);
    [(p.0, p.1, a.player_face), (p.0 + f.0 * gap, p.1 + f.1 * gap, face_of((-f.0, -f.1)))]
}

/// adds (or replaces) the stage "duel" of model `me`, with the character `other` standing on it as the opponent. Call for both sides before run_duel.
pub fn duel_stage(me: &mut Model, other: &Model, order: &[i32], charms: &[i32], first: bool, gap: i32) {
    me.arena = true;          // player against player uses the Arena damage rules
    let mut sc = Scratch::new();
    let mut stats = get_ctx(other, &mut sc, charms, order).a.clone();
    stats.insert("RankScale".to_string(), other.fc.prank);
    let at = starts(if first { me } else { other }, gap)[if first { 1 } else { 0 }];
    let kind = Kind { rinfo: None, bar0: 0.0, elm: [1.0; 6], resil: false, mv: other.player_move, prio: (0, 0), interval: 1.0, stats, body: other.player_body.clone(), centre: other.player_centre, skills: vec![] };
    let stage = Stage { name: "duel".to_string(), kinds: vec![kind], units: vec![(0, at.0, at.1, at.2)], waves: vec![], level: me.fc.plevel, fixed_mon: 0.0, own_turns: false, rules: None, stype: "PlayerDuel".to_string() };
    match me.stage_ix.get("duel") { Some(&i) => me.stages[i] = stage, None => { me.stage_ix.insert("duel".to_string(), me.stages.len()); me.stages.push(stage); } }
}

/// the whole-battle scales of player-against-player fights. WHEN the game applies them is inferred (their caller is not in the client)
fn duel_scale(sides: [&Duelist; 2], stats: [&HashMap<String, f64>; 2], server_days: i32) -> f64 {
    let m = sides[0].m; let p = &m.pvp; let level = m.fc.plevel;
    let bal = sides.iter().map(|c| p.balance.get(&format!("{},{}", level, c.rank)).copied().unwrap_or(1.0)).sum::<f64>() / 2.0;          // no row for this level and rank: 1
    let mut avg = p.avg_rank.first().map_or(0, |r| r.1); for &(d, r) in &p.avg_rank { if d <= server_days { avg = r; } }
    let ranks: Vec<i32> = sides.iter().map(|c| {
        let ids: Vec<i32> = c.order.iter().map(|i| c.m.skills[i].rank).chain(c.charms.iter().map(|i| c.m.charm_ranks.get(i).copied().unwrap_or(0))).filter(|&r| r > 0).collect();
        if ids.is_empty() { 0 } else { ids.iter().sum::<i32>() / ids.len() as i32 } }).collect();
    let curve = |r: i32| p.rank_curve[(r.max(0) as usize).min(p.rank_curve.len() - 1)];
    let mine = curve((ranks[0] + ranks[1]) / 2);
    let rank_k = if mine > 0.0 { (curve(avg) / mine).min(1.0) } else { 1.0 };
    // the softest of the two must be able to take 1 / min_survival of its own expected hits
    let g = |v: &HashMap<String, f64>, k: &str| v.get(k).copied().unwrap_or(0.0);
    let share = |v: &HashMap<String, f64>, n: &str| { let base = g(v, &format!("Base{}Value", n)); g(v, n) + g(v, &format!("{}Value", n)) / if base != 0.0 { base } else { 1.0 } };
    let min_ba = share(stats[0], "BlockAvoidPercent").min(share(stats[1], "BlockAvoidPercent"));
    let min_ca = share(stats[0], "CritAvoidPercent").min(share(stats[1], "CritAvoidPercent"));
    let worst = stats.iter().map(|v| {
        let els = |k: &str| ELN.iter().fold(0.0, |t, n| t + g(v, &format!("{}{}", n, k)));
        let over = |x: &str, y: &str| if g(v, y) > 0.0 { g(v, x) / g(v, y) } else { 0.0 };
        let c = (0.05 + share(v, "CritRatePercent") - min_ca).max(0.0).min(1.0); let cp = (g(v, "CritPowerPercent") - min_ca).max(1.3);
        let bk = (share(v, "BlockPercent") - min_ba).max(0.0).min(1.0); let bv = (g(v, "BlockValuePercent") - min_ba).max(1.5);
        let mut x = g(v, "Attack") * g(v, "Attack") / (g(v, "Attack") + g(v, "Defence")) / g(v, "MaxHp") * (1.0 - c + c * cp) / (1.0 - bk + bk * bv);
        let up = if g(v, "BaseElementAdd") > 0.0 { els("DamageAdd") / (5.0 * g(v, "BaseElementAdd")) } else { 0.0 };
        let down = if g(v, "BaseElementReduce") > 0.0 { els("DamageReduce") / (5.0 * g(v, "BaseElementReduce")) } else { 0.0 };
        x *= (1.0 + up + (over("KongFuMaster", "BaseKongFuMaster") + over("ElementMaster", "BaseElementMaster")) / 2.0) / (1.0 + down + (over("KongFuResistance", "BaseKongFuResistance") + over("ElementResistance", "BaseElementResistance")) / 2.0);
        x * (1.0 + g(v, "DmgAddPercent") + g(v, "PlayerDmgAddScale")) / (1.0 + g(v, "DmgReducePercent") + g(v, "PlayerDmgReduceScale"))
    }).fold(f64::INFINITY, f64::min);
    bal * rank_k * if worst > p.min_survival { p.min_survival / worst } else { 1.0 }
}

impl<'a> Fight<'a> {
    /// the other character's fight. Only one of the two is ever borrowed by a running method: a side that is being hit queues instead of calling back.
    fn peer(&self) -> &'a mut Fight<'a> { unsafe { &mut *self.duel.expect("a duel") } }
    /// the stand-in takes over the real character's place, statuses and health
    fn mirror(&mut self) {
        let o = &self.peer().units[0];
        let (x, y, face, round, buffs, hp) = (o.x, o.y, o.face, o.round, o.buffs.clone(), if o.hp <= 0.0 { 0.0 } else { o.hp });
        let u = &mut self.units[1]; u.x = x; u.y = y; u.face = face; u.round = round; u.buffs = buffs; u.hp = hp;
        self.refresh_side(1);
    }
    /// a status this side puts on the other character
    pub(super) fn duel_status(&mut self, b: &Rc<BuffDef>) {
        if self.taking { self.outbox.push(Thrown::Status(b.clone())); return; }
        let o = self.peer(); o.rng = self.rng.clone(); o.add_status(0, b); self.rng = o.rng.clone();
        self.mirror();
    }
    /// a hit of this side's character on the other one
    pub(super) fn duel_hit(&mut self, dmg: f64) {
        if self.taking { self.outbox.push(Thrown::Hit(dmg)); return; }
        let o = self.peer();
        self.duel_deliver(o, dmg);
        for x in o.outbox.drain(..).collect::<Vec<_>>() {
            match x { Thrown::Status(b) => self.add_status(0, &b), Thrown::Hit(d) => o.duel_deliver(self, d) }
        }
        self.outbox.clear();          // ASSUMED: what a reaction throws back does not bounce again
        self.mirror();
    }
    fn duel_deliver(&mut self, o: &mut Fight<'a>, dmg: f64) {
        if o.units[0].hp <= 0.0 || o.shadow { return; }
        let mut red = o.units[0].red; let mut dg = 1.0;
        for md in o.reds.clone().iter() { let c = o.cond_k(md, 1, self.cast_el.unwrap_or(5)); if c > 0.0 { red += md.add * c; } }
        for s in &o.units[0].buffs { if s.b.dodge != 0.0 { dg *= 1.0 - s.b.dodge; } }
        let x = dmg * self.duel_scale * self.cast_pvp / (1.0 + red).max(0.1) * (1.0 - o.units[0].fin) * dg;
        let room = o.units[0].hp.max(0.0) + o.units[0].shields.iter().fold(0.0, |t, s| t + s.amount);
        self.dealt += x.min(room);
        o.rng = self.rng.clone(); o.taking = true; o.take_hit(1, x); o.taking = false; self.rng = o.rng.clone();
    }
}

/// one duel. duel_stage must have been called for both models.
pub fn run_duel(a: &Duelist, b: &Duelist, seed: u32, server_days: i32, rounds: i32, scale: Option<f64>) -> DuelResult {
    let sides = [a, b];
    let mut scratch = [Scratch::new(), Scratch::new()];
    let mut fa = Box::new(Fight::new(a.m, &mut scratch[0], &a.order, &a.charms, a.m.stage_ix["duel"], seed));
    let mut fb = Box::new(Fight::new(b.m, &mut scratch[1], &b.order, &b.charms, b.m.stage_ix["duel"], seed));
    let mut rng = Rng::new(seed);
    let at = starts(a.m, (fa.units[1].x - fa.units[0].x).abs().max((fa.units[1].y - fa.units[0].y).abs()));
    let scale = scale.unwrap_or_else(|| duel_scale(sides, [&fa.ctx.a, &fb.ctx.a], server_days));
    for (i, f) in [&mut fa, &mut fb].into_iter().enumerate() {
        let u = &mut f.units[0]; u.x = at[i].0; u.y = at[i].1; u.face = at[i].2;
        f.turn = 1; f.duel_scale = scale;
    }
    let (pa, pb): (*mut Fight, *mut Fight) = (&mut *fa, &mut *fb);
    fa.duel = Some(pb); fb.duel = Some(pa);
    // SAFETY: the two boxes outlive every call below, and only one of them is borrowed at a time (see Fight::peer)
    let f: [*mut Fight; 2] = [pa, pb];
    macro_rules! side { ($i:expr) => { unsafe { &mut *f[$i] } }; }
    for i in 0..2 {
        let s = side!(i); s.rng = rng.clone();
        s.anchor = s.ctx.kit.anchor.map_or(0, |k| k.0);
        s.stage_start(&sides[i].order, &sides[i].charms); s.effect_start(&[], "PlayerDuel"); s.kit_start();
        rng = s.rng.clone();
    }
    for i in 0..2 { side!(i).mirror(); }
    let mut turns = 0;
    let mut played = [0i32; 2]; let mut missed = [0i32; 2];
    while side!(0).units[0].hp > 0.0 && side!(1).units[0].hp > 0.0 && ((side!(0).units[0].round + side!(1).units[0].round) as f64) / 2.0 < rounds as f64 {
        let (ta, tb) = (side!(0).units[0].t, side!(1).units[0].t);
        let i = if ta < tb { 0 } else if tb < ta { 1 } else { rng.int(2) };
        { let s = side!(i); s.mirror(); }
        { let o = side!(1 - i); o.mirror(); }
        let (now, round);
        {
            let s = side!(i);
            s.turn = played[i] + 1; s.stage_turn();
            now = s.units[0].t; s.now = now; { let u = &mut s.units[0]; u.t += u.interval; u.round += 1; }
            round = s.units[0].round; s.my_turn = true;
        }
        turns += 1;
        let frozen;
        {
            // what the other put on this character ticks now, on its stand-in over there
            let o = side!(1 - i); o.my_turn = false; o.now = now;
            o.rng = rng.clone();
            o.tick_burn(1); o.tick_dots(1);
            { let g = &mut o.units[1]; g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0.0; }
            frozen = o.units[1].ctrl_acc >= 1.0; if frozen { o.units[1].ctrl_acc -= 1.0; }
            rng = o.rng.clone();
        }
        if side!(i).units[0].hp <= 0.0 { break; }
        if frozen {
            let o = side!(1 - i); o.rng = rng.clone(); o.emit("thaw", 1, -1, false, 0.0, 1.0); rng = o.rng.clone();
        } else {
            let dealt_before;
            {
                let s = side!(i); s.rng = rng.clone(); dealt_before = s.dealt;
                let ready: Vec<usize> = (0..s.units[0].skills.len()).filter(|&k| { let sk = &s.units[0].skills[k]; round - sk.last > sk.cd }).collect();
                let budget = s.move_of(0);
                s.my_turn_play(&mut scratch[i], ready, budget, round, played[i], &mut missed[i], false);
                played[i] += 1; rng = s.rng.clone();
            }
            if side!(i).dealt > dealt_before && side!(1 - i).units[0].hp > 0.0 {
                let o = side!(1 - i); o.rng = rng.clone(); o.emit("foe_cast", 1, -1, false, 0.0, 1.0); rng = o.rng.clone();
            }
        }
        if frozen { let s = side!(i); s.rng = rng.clone(); s.end_turn(0); rng = s.rng.clone(); }
        {          // knocked back or pulled
            let (x, y) = { let t = &side!(i).units[1]; (t.x, t.y) };
            let o = side!(1 - i); o.units[0].x = x; o.units[0].y = y;
        }
        side!(i).mirror(); side!(1 - i).mirror();
        if side!(1 - i).units[0].hp > 0.0 { let o = side!(1 - i); o.rng = rng.clone(); o.end_foe(1); rng = o.rng.clone(); }
        let other_alive = side!(1 - i).units[0].hp > 0.0;
        let s = side!(i);
        if s.shadow { if other_alive { s.units[0].hp = 0.0; } s.shadow = false; }
    }
    let (ua, ub) = (&side!(0).units[0], &side!(1).units[0]);
    let winner = if ua.hp > 0.0 && ub.hp <= 0.0 { 0 } else if ub.hp > 0.0 && ua.hp <= 0.0 { 1 } else { -1 };
    DuelResult { winner, turns, scale, dealt: [side!(0).dealt, side!(1).dealt], hp: [ua.hp.max(0.0), ub.hp.max(0.0)], max: [ua.mx, ub.mx] }
}
