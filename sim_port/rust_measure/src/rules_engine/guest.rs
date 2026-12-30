//! Monsters played by the arena engine (royale::Guest) inside a player fight. Only used by stages passed to
//! Model::use_arena_monsters; every other fight never comes here. Damage, shields, counters and the player's side
//! stay in this engine; the arena side decides movement, aim, hit grids, statuses, passives, ground items, summons.
use super::*;
use crate::royale::{Data, Event, Guest, Mods, Rules};

/// The status that carries an arena monster's stat changes, and the first id for arena debuffs on the player.
const MONSTER_MODS: i32 = 999_000;
const DEBUFF: i32 = 999_100;

/// Behaviour data for one stage: the monster id of each stage unit, and which kind each summonable monster uses.
pub struct GuestStage { data: Data, rules: Rules, ids: Vec<i32>, summons: HashMap<i32, usize> }

pub struct GuestLink<'a> {
    g: Guest<'a>,
    /// the player who is unit 0 just now
    pub(super) host: usize,
    st: &'a GuestStage,
    /// arena monster number -> unit index here
    map: Vec<usize>,
    /// HP share, shield share the arena side was last told, per monster
    told: Vec<(f64, f64)>,
    hits: Vec<u32>,
    /// events from the player's own movement, applied once the current action is over
    queue: Vec<Event>,
    landed: Vec<(usize, usize, i32)>,
}

impl Model {
    /// Stage `name`: let its monsters act as in the arena engine. `data` is royale::Data::load of the behaviour
    /// export; `spots` is (monster id, x, y) for every monster of the stage. Survival rules only. A monster the stage
    /// can summon needs a kind in the stage (stage "summons": {monster id: kind number}); without one the fight counts
    /// it in `unsupported` and leaves it out.
    pub fn use_arena_monsters(&mut self, name: &str, mut data: Data, spots: &[(i32, i32, i32)]) -> Result<(), String> {
        let si = *self.stage_ix.get(name).ok_or_else(|| format!("no stage {name}"))?;
        let mut ids = vec![];
        for &(_, x, y, _) in &self.stages[si].units {
            let mid = spots.iter().find(|s| s.1 == x && s.2 == y).ok_or_else(|| format!("no monster id given for the one at {x},{y}"))?.0;
            if !data.knows(mid) { return Err(format!("monster {mid} is not in the behaviour data")); }
            ids.push(mid);
        }
        let mut summons = HashMap::new();
        for (k, &mid) in self.stages[si].units.iter().map(|u| u.0).zip(&ids) { summons.insert(mid, k); }
        let st = self.data.get("stages").get(name);
        if st.has("summons") { for (mid, k) in st.get("summons").obj() { summons.insert(mid.parse().map_err(|_| format!("bad summon id {mid}"))?, k.i() as usize); } }
        for (&mid, &k) in &summons {
            let kind = &self.stages[si].kinds[k];
            data.set_body(mid, kind.body.clone());
            data.set_stats(mid, kind.stats["MaxHp"], kind.stats["Attack"], kind.stats["Defence"]);
        }
        data.host(self.ground.iter().map(|g| *g != 0).collect(), self.player_body.clone());
        let rules = Rules::new(&data, &[]);
        self.guests.insert(si, GuestStage { data, rules, ids, summons });
        Ok(())
    }
}

impl<'a> GuestLink<'a> {
    pub(super) fn new(m: &'a Model, stage: usize, seed: u32) -> Option<GuestLink<'a>> { GuestLink::at(m, stage, seed, &[m.player_pos]) }

    /// with the players standing on `players`
    pub(super) fn at(m: &'a Model, stage: usize, seed: u32, players: &[(i32, i32)]) -> Option<GuestLink<'a>> {
        let gs = m.guests.get(&stage).filter(|_| m.surv)?;
        let st = &m.stages[stage];
        let spots: Vec<(i32, i32, i32, usize)> = st.units.iter().zip(&gs.ids).map(|(u, &id)| (id, u.1, u.2, u.3)).collect();
        let n = spots.len();
        Some(GuestLink { host: 0, g: Guest::party(&gs.data, &gs.rules, seed ^ 0x5eed, players, &spots), st: gs, map: (1..=n).collect(), told: vec![(1.0, 0.0); n], hits: vec![0; n], queue: vec![], landed: vec![] })
    }
    pub(super) fn player_gone(&mut self, p: usize) { self.g.player_gone(p); }
    fn number(&self, gi: usize) -> Option<usize> { self.map.iter().position(|&i| i == gi) }
}

fn buff(id: i32, mods: Mods, rounds: i32, debuff: bool) -> Rc<BuffDef> {
    // the arena data keeps move distance in ten-thousandths of a grid
    let mods = mods.into_iter().map(|(k, v)| if k == "MoveDist" { (k, v * 10000.0) } else { (k, v) }).collect();
    let mut b = taunted();
    let x = Rc::make_mut(&mut b);
    x.id = id; x.rounds = rounds; x.mods = mods; x.taunt = false; x.debuff = debuff;
    b
}

impl<'a> Fight<'a> {
    pub(super) fn guest_plays(&self, gi: usize) -> bool { self.guest.as_ref().map_or(false, |l| l.number(gi).is_some()) }

    fn max_hp(&self, i: usize) -> f64 { self.m.stages[self.stage].kinds[self.units[i].kind].stats["MaxHp"] }

    /// The fight round as the main loop counts it: average turns of the units still standing, summons aside.
    fn fight_round(&self) -> i32 {
        let (mut sum, mut live) = (0i64, 0i64);
        for (i, u) in self.units.iter().enumerate() { if u.own.is_none() && !u.minion && (i == 0 || u.hp > 0.0) { sum += u.round as i64; live += 1; } }
        if live == 0 { 1 } else { ((sum + live - 1) / live).max(1) as i32 }
    }

    /// Damage against an arena monster: its shield first, and the blow is noted for its passives.
    pub(super) fn guest_soak(&mut self, di: usize, dmg: f64) -> f64 {
        let Some(l) = self.guest.as_mut() else { return dmg };
        let Some(k) = l.number(di) else { return dmg };
        if dmg <= 0.0 { return dmg; }
        l.hits[k] += 1;
        let a = self.units[di].gshield.min(dmg);
        self.units[di].gshield -= a;
        dmg - a
    }

    fn set_mods(&mut self, i: usize, mods: Mods) {
        let had = self.units[i].buffs.iter().position(|s| s.b.id == MONSTER_MODS);
        if mods.is_empty() && had.is_none() { return; }
        if let Some(p) = had { self.units[i].buffs.remove(p); }
        if !mods.is_empty() { let b = buff(MONSTER_MODS, mods, -1, false); self.units[i].buffs.push(Status { b, left: -1, stacks: 1 }); }
        self.refresh_side(i);
    }

    /// Tell the arena side what happened to its monsters here, and play what their passives answer.
    pub(super) fn guest_flush(&mut self) {
        if self.guest.is_none() { return; }
        let queued = std::mem::take(&mut self.guest.as_mut().unwrap().queue);
        if !queued.is_empty() { self.guest_apply(queued, None); }
        let mut k = 0;
        while k < self.guest.as_ref().unwrap().map.len() {
            let i = self.guest.as_ref().unwrap().map[k];
            if i == usize::MAX { k += 1; continue; }          // a summon left out
            let max = self.max_hp(i);
            let share = if self.units[i].gone { 0.0 } else { (self.units[i].hp / max).max(0.0) };
            let (shield, pos) = (self.units[i].gshield / max, (self.units[i].x, self.units[i].y));
            let l = self.guest.as_mut().unwrap();
            let hits = std::mem::take(&mut l.hits[k]);
            if share > 0.0 { l.g.place(k, pos); }
            if hits > 0 || (share - l.told[k].0).abs() > 1e-9 || (shield - l.told[k].1).abs() > 1e-9 {
                l.told[k] = (share, shield);
                let ev = l.g.struck(k, share, shield, hits);
                self.guest_apply(ev, None);
                self.guest_read(k);
            }
            k += 1;
        }
    }

    /// Take over what the arena side changed on monster k: heals, shields, stat changes, leaving the field.
    fn guest_read(&mut self, k: usize) {
        let l = self.guest.as_ref().unwrap();
        let (i, told, s) = (l.map[k], l.told[k], l.g.state(k));
        if i == usize::MAX { return; }
        let max = self.max_hp(i);
        if self.units[i].gone { return; }
        if !s.alive { if self.units[i].hp > 0.0 { self.park(i); } return; }
        if self.units[i].hp > 0.0 && (s.share - told.0).abs() > 1e-9 { self.units[i].hp = (self.units[i].hp + (s.share - told.0) * max).min(max); }
        if (s.shield - told.1).abs() > 1e-9 { self.units[i].gshield = (self.units[i].gshield + (s.shield - told.1) * max).max(0.0); }
        let now = ((self.units[i].hp / max).max(0.0), self.units[i].gshield / max);
        self.guest.as_mut().unwrap().told[k] = now;
        self.set_mods(i, s.mods);
    }

    fn guest_apply(&mut self, events: Vec<Event>, acting: Option<usize>) {
        let m = self.m;
        for e in events {
            if !self.anyone_up() { return; }
            let who = match &e { Event::At { k, .. } | Event::Cast { k, .. } => Some(*k), Event::Hit(h) => Some(h.by), Event::Spawn { .. } => None };
            if who.map_or(false, |k| self.guest.as_ref().unwrap().map[k] == usize::MAX) { continue; }
            match e {
                Event::At { k, pos } => {
                    let i = self.guest.as_ref().unwrap().map[k];
                    if self.units[i].hp > 0.0 && pos != (self.units[i].x, self.units[i].y) { self.foe_moved(i, pos.0, pos.1); }
                }
                Event::Hit(h) => {
                    self.activate(h.to);
                    if self.units[0].hp <= 0.0 { continue; }
                    let i = self.guest.as_ref().unwrap().map[h.by];
                    if acting == Some(i) && self.units[i].hp <= 0.0 { continue; }          // fell on the way
                    let more = h.mods.iter().find(|x| x.0 == "StatusDmgAddPer").map_or(0.0, |x| x.1);
                    self.set_mods(i, h.mods);
                    let el = if (100..=104).contains(&h.el) { (h.el - 100) as usize } else { EL_NONE };
                    let sk = MSkill { id: h.sid, el, mode: Mode::Once, hits_n: 1, falloff: 0.0, fr: h.f, fxk: 0.0, shape: None, buffs: vec![], fall_pow: vec![], slices: vec![], knock: 0, knock_p: 0.0, stance: None };
                    self.mon_hit(i, &sk, 1.0 + more);
                    self.guest.as_mut().unwrap().landed.push((h.to, i, h.sid));
                }
                Event::Cast { to, k, sid, left } => {
                    self.activate(to);
                    if self.units[0].hp <= 0.0 { continue; }
                    let l = self.guest.as_mut().unwrap();
                    let i = l.map[k];
                    let reached = l.landed.contains(&(to, i, sid));
                    l.landed.retain(|x| *x != (to, i, sid));
                    if self.units[i].hp <= 0.0 { continue; }
                    let known = m.mskills.get(&sid);
                    let mut debuffed = false;
                    if let Some(sk) = known {
                        if let Some(st) = &sk.stance { self.units[i].stance = Some(st.clone()); }
                        if reached {
                            for b in &sk.buffs { if !b.self_ { debuffed = true; if b.chance >= 1.0 || self.rng.random() < b.chance { self.add_status(0, b); } } }
                            if sk.knock > 0 { self.push_unit(i, 0, sk.knock, sk.knock_p); let p = (self.units[0].x, self.units[0].y); let q = self.guest.as_mut().unwrap().g.player_moved(to, p); self.guest.as_mut().unwrap().queue.extend(q); }
                        }
                    }
                    if !debuffed { for (id, mods, rounds) in left { if !mods.is_empty() { let b = buff(DEBUFF + id % 100_000, mods, rounds, true); self.add_status(0, &b); } } }
                    let el = known.map_or(-1, |s| s.el as i32);
                    self.emit("foe_cast", i, el, false, 0.0, 1.0);
                }
                Event::Spawn { k, mid, .. } => {
                    let l = self.guest.as_ref().unwrap();
                    debug_assert_eq!(k, l.map.len());
                    let s = l.g.state(k);
                    let Some(&ki) = l.st.summons.get(&mid) else {
                        self.unsupported += 1;
                        let l = self.guest.as_mut().unwrap(); l.map.push(usize::MAX); l.told.push((0.0, 0.0)); l.hits.push(0);
                        continue;
                    };
                    let kind = &m.stages[self.stage].kinds[ki];
                    let mut u = new_unit(1, s.pos.0, s.pos.1, 0, kind.interval, kind.body.clone(), kind.centre);
                    u.hp = if s.alive { s.share * kind.stats["MaxHp"] } else { 0.0 }; u.resil = kind.resil; u.bar = kind.bar0; u.mv = kind.mv; u.prio = kind.prio; u.kind = ki; u.minion = true;
                    u.t = self.now + kind.interval; u.gone = !s.alive;
                    let i = self.units.len();
                    self.units.push(u);
                    let l = self.guest.as_mut().unwrap(); l.map.push(i); l.told.push((s.share.max(0.0), s.shield)); l.hits.push(0);
                    self.units[i].gshield = s.shield * self.max_hp(i);
                }
            }
        }
    }

    /// One monster turn.
    pub(super) fn guest_turn(&mut self, gi: usize, budget: i32) {
        self.guest_flush();
        if self.units[gi].hp <= 0.0 { return; }
        let round = self.fight_round();
        let at: Vec<(i32, i32)> = (0..self.players()).map(|p| { let u = &self.units[self.unit_of(p)]; (u.x, u.y) }).collect();
        let l = self.guest.as_mut().unwrap();
        let k = l.number(gi).unwrap();
        let mut ev = vec![];
        for (p, &at) in at.iter().enumerate() { ev.extend(l.g.player_moved(p, at)); }
        ev.extend(l.g.turn(k, budget, round));
        self.guest_apply(ev, Some(gi));
        self.guest_read(k);
        // the others may have been healed, shielded or boosted by this turn
        for j in 0..self.guest.as_ref().unwrap().map.len() { if j != k { self.guest_read(j); } }
    }

    pub(super) fn guest_skip(&mut self, gi: usize) {
        let Some(l) = self.guest.as_mut() else { return };
        let Some(k) = l.number(gi) else { return };
        l.g.skip(k);
        self.guest_read(k);
    }

    pub(super) fn guest_host_turn(&mut self) {
        if self.guest.is_none() { return; }
        let p = (self.units[0].x, self.units[0].y);
        let l = self.guest.as_mut().unwrap();
        let mut ev = l.g.player_moved(l.host, p);
        ev.extend(l.g.player_turn(l.host));
        self.guest_apply(ev, None);
    }

    pub(super) fn guest_moved(&mut self) {
        let p = (self.units[0].x, self.units[0].y);
        if let Some(l) = self.guest.as_mut() { let ev = l.g.player_moved(l.host, p); l.queue.extend(ev); }
    }
}

#[cfg(test)]
#[path = "guest_tests.rs"]
mod tests;
