//! Guest: the monsters of another fight behaving as they do here.
//! The player engine (rules_engine.rs) owns the fight, the player's side and every damage number. This side decides
//! where each monster walks, what it aims at, which grids each hit covers, what its statuses, passives, ground items
//! and summons do. Each player stands in as a unit that is never hurt here. What happens is handed back as events, in
//! order.
use super::*;

/// The stand-in's monster id.
const HOST: i32 = -1;

pub type Mods = Vec<(String, f64)>;

/// A hit that reached the player: the monster (its number, see `Guest`), the hit's table factor, the monster's status
/// stats at that moment, and the skill's element (100 Wind .. 104 Dark) and id.
#[derive(Debug, Clone)]
pub struct Landed { pub to: usize, pub by: usize, pub f: f64, pub el: i32, pub sid: i32, pub mods: Mods }

/// Monsters are numbered from 0 in the order given to `Guest::new`; summoned ones follow in the order they appear.
#[derive(Debug, Clone)]
pub enum Event {
    /// monster k now stands here
    At { k: usize, pos: P },
    Hit(Landed),
    /// monster k finished using a skill, whether or not it reached the player. `left`: statuses it put on the player
    Cast { to: usize, k: usize, sid: i32, left: Vec<(i32, Mods, i32)> },
    Spawn { k: usize, mid: i32, pos: P },
}

/// What a monster looks like to the host: its status stats, shield (share of its HP), HP share, place and whether it stands.
#[derive(Debug, Clone)]
pub struct State { pub mods: Mods, pub shield: f64, pub share: f64, pub pos: P, pub alive: bool }

impl Data {
    /// Set the floor of this fight and the player's body.
    pub fn host(&mut self, ground: Vec<bool>, body: Vec<P>) {
        self.ground = ground;
        let n = body.len() as f64;
        let centre = (body.iter().map(|c| c.0 as f64).sum::<f64>() / n, body.iter().map(|c| c.1 as f64).sum::<f64>() / n);
        self.monsters.insert(HOST, Monster { prio: vec![], name: "player".into(), hp: 1e18, atk: 0.0, def: 1.0, speed: 1.0, mv: 0, crit: 0.0, crit_avoid: 0.0,
            crit_power: 0.0, block: 0.0, block_avoid: 0.0, add: 0.0, red: 0.0, body, centre, skills: vec![], passives: vec![],
            elem_add: [0.0; 5], elem_red: [0.0; 5], base_add: 1.0, base_red: 1.0 });
    }
    pub fn knows(&self, mid: i32) -> bool { self.monsters.contains_key(&mid) }
    /// A summoned creature has no stats of its own in the behaviour data: the host gives the ones it worked out from the summoner.
    pub fn set_stats(&mut self, mid: i32, hp: f64, atk: f64, def: f64) {
        if let Some(m) = self.monsters.get_mut(&mid) { if !(m.hp > 0.0) { m.hp = hp; m.atk = atk; m.def = def.max(1.0); } }
    }
    /// The host knows this monster's size: both sides must cover the same grids.
    pub fn set_body(&mut self, mid: i32, body: Vec<P>) {
        if let Some(m) = self.monsters.get_mut(&mid) {
            let n = body.len() as f64;
            m.centre = (body.iter().map(|c| c.0 as f64).sum::<f64>() / n, body.iter().map(|c| c.1 as f64).sum::<f64>() / n);
            m.body = body;
        }
    }
}

pub struct Guest<'a> { f: Fight<'a> }

impl<'a> Guest<'a> {
    /// `monsters`: (monster id, grid x, grid y, facing) as they stand at the start.
    pub fn new(d: &'a Data, rules: &'a Rules, seed: u32, host: P, monsters: &[(i32, i32, i32, usize)]) -> Guest<'a> { Guest::party(d, rules, seed, &[host], monsters) }

    /// The same with several players: units 0.. stand in for them, the monsters follow.
    pub fn party(d: &'a Data, rules: &'a Rules, seed: u32, hosts: &[P], monsters: &[(i32, i32, i32, usize)]) -> Guest<'a> {
        let mut f = Fight { d, rules, rng: Rng::new(seed), units: vec![], traps: vec![], round: 1, occ: vec![0; GN], acting: usize::MAX,
            log: None, falls: HashMap::new(), later: vec![], now: None, scorch: HashMap::new(), eyes: 0,
            el: 0, sid: 0, pending: vec![], affix: false, tag: String::new(), probe: None, probed: (None, [0; 8], vec![]), ties: vec![], nbest: 0,
            sink: Some(hosts.len()), events: vec![], mv_over: None };
        for &h in hosts { f.spawn(HOST, 0, h, None, 0, vec![]); }
        for &(mid, x, y, face) in monsters {
            let u = f.spawn(mid, 1, (x, y), None, 0, vec![]);
            f.units[u].face = face;
        }
        for u in hosts.len()..f.units.len() { f.open(u); }
        f.drain();
        f.events.clear();
        Guest { f }
    }

    fn take(&mut self) -> Vec<Event> { std::mem::take(&mut self.f.events) }

    pub fn state(&self, k: usize) -> State {
        let f = &self.f;
        let u = k + f.hosts();
        let x = &f.units[u];
        let max = f.mon(u).hp;
        let mut mods: Mods = vec![];
        for a in &x.st {
            for (name, v) in &f.d.statuses[a.def].mods {
                match mods.iter_mut().find(|m| m.0 == *name) { Some(m) => m.1 += v * a.stacks as f64, None => mods.push((name.clone(), v * a.stacks as f64)) }
            }
        }
        State { mods, shield: (x.shield + x.guard) / max, share: x.hp / max, pos: x.pos, alive: x.alive }
    }

    /// The player moved: ground items where it arrives go off.
    pub fn host_moved(&mut self, to: P) -> Vec<Event> { self.player_moved(0, to) }

    pub fn player_moved(&mut self, h: usize, to: P) -> Vec<Event> {
        let f = &mut self.f;
        let was = f.units[h].pos;
        if to != was && f.units[h].alive {
            f.lift(h);
            f.place(h, to);
            f.traps_on(h, Some(was));
            f.drain();
        }
        self.take()
    }

    /// The player's turn starts: ground items under it go off.
    pub fn host_turn(&mut self) -> Vec<Event> { self.player_turn(0) }

    pub fn player_turn(&mut self, h: usize) -> Vec<Event> {
        self.f.scorch.retain(|k, _| k.0 != h);
        self.f.falls.clear();
        self.f.traps_on(h, None);
        self.f.drain();
        self.take()
    }

    /// Player h has fallen: it is no longer a target and frees its grid.
    pub fn player_gone(&mut self, h: usize) {
        let f = &mut self.f;
        if f.units[h].alive { f.lift(h); f.units[h].alive = false; }
    }

    /// The host changed monster k's HP, shield or place (damage, knockback). `hits`: how many times it was struck.
    /// Passives that answer being hit or lost HP act, and a monster at 0 falls.
    pub fn struck(&mut self, k: usize, share: f64, shield: f64, hits: u32) -> Vec<Event> {
        let f = &mut self.f;
        let u = k + f.hosts();
        if !f.units[u].alive { return vec![]; }
        let max = f.mon(u).hp;
        let lost = f.units[u].hp - share.max(0.0) * max;
        f.units[u].hp -= lost;
        if lost > 0.0 { f.units[u].lost += lost; }
        // the host owns the shields' size: keep them in one pool that runs out as the status does
        let had = f.units[u].shield + f.units[u].guard;
        if shield * max < had { let cut = had - shield * max; let g = f.units[u].guard.min(cut); f.units[u].guard -= g; f.units[u].shield -= cut - g; }
        if hits == 0 && lost <= 0.0 { return self.take(); }
        f.watch(u);
        for _ in 0..hits { f.answer(u, 0); }
        f.drain();
        if f.units[u].alive && f.units[u].hp <= 0.0 { let over = -f.units[u].hp; f.kill(0, u, over); f.drain(); }
        self.take()
    }

    /// Bring a monster's place in line with the host's (after a knockback).
    pub fn place(&mut self, k: usize, pos: P) {
        let f = &mut self.f;
        let u = k + f.hosts();
        if !f.units[u].alive || f.units[u].pos == pos { return; }
        f.lift(u);
        f.place(u, pos);
    }

    /// Monster k's turn with `budget` steps, in fight round `round`.
    pub fn turn(&mut self, k: usize, budget: i32, round: i32) -> Vec<Event> {
        let f = &mut self.f;
        let u = k + f.hosts();
        if round > f.round { f.round = round; f.new_round(); }
        if f.units[u].alive {
            f.mv_over = Some(budget);
            f.turn(u);
            f.mv_over = None;
        }
        self.take()
    }

    /// Monster k loses its turn (control): its cool-downs and timers still run.
    pub fn skip(&mut self, k: usize) {
        let h = self.f.hosts();
        let x = &mut self.f.units[k + h];
        x.turns += 1;
        for a in &mut x.st { if a.left != i32::MAX { a.left -= 1; } }
        x.st.retain(|a| a.left > 0);
        if x.guard_left > 0 && x.guard_left != i32::MAX { x.guard_left -= 1; if x.guard_left == 0 { x.guard = 0.0; } }
    }
}

impl<'a> Fight<'a> {
    /// The statuses on the stand-in, to tell which ones a skill added.
    /// how many units at the front stand in for players (at least one, so monster numbers stay right)
    pub(super) fn hosts(&self) -> usize { self.sink.unwrap_or(1) }
    pub(super) fn host_statuses(&self) -> Vec<(usize, usize, i32, i32)> {
        match self.sink { Some(n) => (0..n).flat_map(|h| self.units[h].st.iter().map(move |a| (h, a.def, a.left, a.stacks))).collect(), None => vec![] }
    }
    pub(super) fn say_cast(&mut self, u: usize, sid: i32, before: Vec<(usize, usize, i32, i32)>) {
        let Some(n) = self.sink else { return };
        for h in 0..n {
            if !self.units[h].alive { continue; }
            let left = self.units[h].st.iter().filter(|a| !before.contains(&(h, a.def, a.left, a.stacks))).map(|a| {
                let s = &self.d.statuses[a.def];
                (s.id, s.mods.iter().map(|(k, v)| (k.clone(), v * a.stacks as f64)).collect(), if a.left == i32::MAX { -1 } else { a.left })
            }).collect();
            // one-time: the next use of the same status is seen again
            self.units[h].st.clear();
            self.events.push(Event::Cast { to: h, k: u - n, sid, left });
        }
    }
    pub(super) fn say_at(&mut self, u: usize) {
        if let Some(n) = self.sink { if u >= n { let pos = self.units[u].pos; self.events.push(Event::At { k: u - n, pos }); } }
    }
}

#[cfg(test)]
#[path = "guest_tests.rs"]
pub(crate) mod tests;
