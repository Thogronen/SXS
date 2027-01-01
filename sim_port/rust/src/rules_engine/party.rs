//! Several players against the monsters of one stage (arena-behaviour stages only).
//! One Fight is the shared world. The player who is acting, or being hit, is unit 0 with their own state in the Fight;
//! the others wait in `spare` with their units further down the list. `activate` swaps them.
use super::*;

pub(super) struct Party<'a> {
    pub(super) spare: Vec<Fight<'a>>,          // spare[p]: player p's state while p is not active (spare[active] holds nothing of use)
    pub(super) slot: Vec<usize>,          // unit index of each player
    pub(super) active: usize,
}

/// Who a Technique's heal or shield reaches in a team (rules skills[id].ally, read from the Technique's text).
/// pick: 0 the n with the lowest HP share, 1 all, 2 chain from the lowest, 3 the caster and the lowest other.
#[derive(Clone, Copy)]
pub(super) struct AllyDef { pick: u8, n: usize, pub(super) r: i32, fall: f64, back: bool }
impl AllyDef {
    /// how many the Technique reaches with n allies in range (the game's "more hits" count)
    pub(super) fn hits(&self, n: usize) -> usize { match self.pick { 1 => n, 0 => n.min(self.n), _ => n.min(1) } }
    pub(super) fn read(row: &Json) -> Option<AllyDef> {
        if !row.has("ally") { return None; }
        let v = row.get("ally").get("v");
        let pick = match v.get("pick").s() { "low" => 0, "all" => 1, "chain" => 2, "self_low" => 3, x => panic!("unknown ally pick {}", x) };
        Some(AllyDef { pick, n: if v.has("n") { v.get("n").i() as usize } else { 1 }, r: v.get("r").i(), fall: if v.has("fall") { v.get("fall").f() } else { 0.0 }, back: v.has("back") && v.get("back").b() })
    }
}

/// One player's part of a team fight.
#[derive(Debug, Clone, Copy, Default)]
pub struct Member { pub dealt: f64, pub taken: f64, pub hp: f64, pub max_hp: f64 }
#[derive(Debug, Clone, Default)]
pub struct TeamResult { pub cleared: bool, pub turns: i32, pub members: Vec<Member> }

/// everything in a Fight that belongs to one player rather than to the map
macro_rules! swap_player { ($a:expr, $b:expr, $($f:ident),*) => { $(std::mem::swap(&mut $a.$f, &mut $b.$f);)* } }
fn swap_state<'a>(a: &mut Fight<'a>, b: &mut Fight<'a>) {
    swap_player!(a, b, m, ramp_n, ally, conv, in_stance, anchor, ctx, burst, counters, was_gap, mines, marks, stored, fcnt, energy, fnext, frosted, surged, again, fire,
        immo, phoenix_used, dealt, btabs, taken, hl, pet_uses, summons, turn, counter_state, kcnt, low, burst_on, cel, heal_charge, had_shield, charge, spent,
        hp_bonus, cast_add, basis, def_diff, diff_spd, cast_dmg, casts, used_once, suppression, mon_suppression, fantasia_mult, ons, mods, reds, on_st, orbs, orb_more, crown, single, suck,
        n_units, by, strike_vul, dot_tick, first_unit, unit_rank, shadow, shadow_done, deaths, fiend_done, next_cast, totem, cast_flat, ward, guard, ustats,
        revive_used, calm);
}

impl<'a> Fight<'a> {
    pub(super) fn me(&self) -> usize { self.party.as_ref().map_or(0, |p| p.active) }
    pub(super) fn players(&self) -> usize { self.party.as_ref().map_or(1, |p| p.slot.len()) }
    pub(super) fn unit_of(&self, p: usize) -> usize { self.party.as_ref().map_or(0, |x| x.slot[p]) }
    pub(super) fn anyone_up(&self) -> bool { (0..self.players()).any(|p| self.units[self.unit_of(p)].hp > 0.0) }

    /// Make player p the one at unit 0.
    pub(super) fn activate(&mut self, p: usize) {
        let Some(mut party) = self.party.take() else { return };
        let a = party.active;
        if p != a {
            swap_state(self, &mut party.spare[a]);
            swap_state(self, &mut party.spare[p]);
            let s = party.slot[p];
            self.units.swap(0, s);
            for u in self.units.iter_mut() { if u.taunt_by == Some(0) { u.taunt_by = Some(s); } else if u.taunt_by == Some(s) { u.taunt_by = Some(0); } }
            party.slot[a] = s; party.slot[p] = 0; party.active = p;
            if let Some(g) = self.guest.as_mut() { g.host = p; }
        }
        self.party = Some(party);
    }

    fn activate_living(&mut self) { if self.units[0].hp <= 0.0 { if let Some(p) = (0..self.players()).find(|&p| self.units[self.unit_of(p)].hp > 0.0) { self.activate(p); } } }

    /// Do something with player p at unit 0, then go back to who was there.
    pub(super) fn on_player<T>(&mut self, p: usize, f: impl FnOnce(&mut Self) -> T) -> T {
        let back = self.me();
        self.activate(p);
        let out = f(self);
        self.activate(back);
        out
    }

    pub(super) fn team_reach(&self, sd: &SkillDef) -> Option<AllyDef> { if self.players() > 1 { sd.ally } else { None } }

    /// living players within r grids of unit `from`, the acting player first
    fn allies(&self, from: usize, r: i32) -> Vec<usize> {
        let me = self.me();
        std::iter::once(me).chain((0..self.players()).filter(|&p| p != me)).filter(|&p| { let i = self.unit_of(p); self.units[i].hp > 0.0 && self.gap(from, i) <= r }).collect()
    }
    pub(super) fn hp_share(&self, p: usize) -> f64 { let u = &self.units[self.unit_of(p)]; u.hp / u.mx }
    fn lowest(&self, mut l: Vec<usize>, n: usize) -> Vec<usize> { l.sort_by(|&a, &b| self.hp_share(a).total_cmp(&self.hp_share(b))); l.truncate(n); l }          // a tie keeps the caster

    fn picks(&self, d: AllyDef) -> Vec<usize> {
        let l = self.allies(0, d.r);
        match d.pick {
            1 => l,
            3 => { let me = self.me(); let mut out = vec![me]; out.extend(self.lowest(l.into_iter().filter(|&p| p != me).collect(), d.n)); out }
            _ => self.lowest(l, d.n),
        }
    }

    /// is there a reason to cast a heal: the caster, or in a team anyone in reach, is below full HP
    pub(super) fn heal_wanted(&self, sd: &SkillDef) -> bool {
        match self.team_reach(sd) {
            None => self.units[0].hp < self.units[0].mx,
            Some(d) => self.allies(0, d.r).into_iter().any(|p| self.hp_share(p) < 1.0),
        }
    }

    /// BattleFormulaHandler.Cure: the healer's stats, plus the healing-received bonuses of the one healed
    fn amount_for(&mut self, p: usize, h: (f64, f64), mult: f64) -> f64 {
        let stats = |f: &Self| if f.units[0].bsig.is_empty() { f.ctx.a.clone() } else { apply_stats(&f.ctx.a, &fold_mods(&f.units[0].buffs)) };
        let mut a = stats(self).clone();
        let theirs = self.on_player(p, |f| { let t = stats(f); ["BeCureAddPercent", "BeCureAdd", "BaseBeCureAdd"].map(|k| (k, g(&t, k))) });
        for (k, v) in theirs { a.insert(k.to_string(), v); }
        (heal_amount(self.m, &a, h) * mult * self.arena_cure()).trunc()
    }

    /// heal player p with the acting player's numbers; returns what went over full HP
    fn heal_ally(&mut self, p: usize, h: (f64, f64), mult: f64) -> f64 {
        let amt = self.amount_for(p, h, mult);
        self.on_player(p, |f| {
            let (was, mx, turns_into_shield) = (f.units[0].hp, f.units[0].mx, f.ctx.kit.heal_shield.is_some());
            f.take_heal(amt, mx);
            if turns_into_shield { 0.0 } else { (amt - (mx - was)).max(0.0) }
        })
    }

    /// a healing Technique in a team: heal whoever it reaches, then the caster's "on heal" Charms act once per one healed
    pub(super) fn team_heal(&mut self, sd: &SkillDef, d: AllyDef, h: (f64, f64)) {
        let bonus = |f: &Self, p: usize| if sd.kit.heal_below > 0.0 && f.hp_share(p) < sd.kit.heal_below { 1.0 + sd.kit.heal_add } else { 1.0 };
        let (jumps, range) = sd.post.iter().find_map(|x| if let Post::Chain { jumps, range, .. } = x { Some((*jumps, *range)) } else { None }).unwrap_or((0, 0));
        let mut targets = self.picks(d);
        let mut healed = vec![0i32; self.players()];
        let mut step = 0;
        while step < targets.len() {
            let p = targets[step];
            let mult = bonus(self, p) * (1.0 - d.fall).powi(healed[p]);
            let over = self.heal_ally(p, h, mult);
            healed[p] += 1;
            self.heal_to = Some(p);
            self.emit("tech_heal", NO, sd.el as i32, sd.single, over, 1.0);
            self.heal_to = None;
            step += 1;
            if d.pick == 2 && step <= jumps as usize {          // the next jump: a random other ally near the one just healed (assumed)
                let prev = if !d.back && step >= 2 { Some(targets[step - 2]) } else { None };          // Back = false: not straight back
                let l: Vec<usize> = self.allies(self.unit_of(p), range).into_iter().filter(|&q| q != p && Some(q) != prev).collect();
                if !l.is_empty() { targets.push(l[self.rng.int(l.len())]); }
            }
        }
    }

    /// Overhealing: heal everyone within r grids of the one just healed
    pub(super) fn heal_around(&mut self, p: usize, r: i32, h: (f64, f64), mult: f64) {
        for q in self.allies(self.unit_of(p), r) { self.heal_ally(q, h, mult); }
    }

    pub(super) fn team_shield(&mut self, d: AllyDef, sh: &ShieldDef) {
        let amt = self.shield_amount(sh);
        for p in self.picks(d) { self.on_player(p, |f| f.push_shield(sh.id, amt, sh.rounds, false)); }
    }

    /// Apply a self/ally buff (e.g., Void Blessing, Gale Dance) to all teammates reached by `d`.
    pub(super) fn team_buff(&mut self, d: AllyDef, b: &Rc<BuffDef>) {
        for p in self.picks(d) { self.on_player(p, |f| { f.apply_buff_row(0, b); }); }
    }

    /// Rejuvenating Elixir: a teammate's potion for the player at unit 0 (their own have had their chance)
    pub(super) fn ally_potion(&mut self) {
        let me = self.me();
        for q in 0..self.players() {
            if q == me || self.units[0].hp <= 0.0 || self.units[self.unit_of(q)].hp <= 0.0 { continue; }
            let Some((count, below, h, mult)) = self.party.as_ref().and_then(|x| x.spare[q].hl.potion.as_ref().map(|p| (p.count, p.below, p.h, p.mult))) else { continue };
            if count <= 0 || self.units[0].hp >= below * self.units[0].mx { continue; }
            let amt = self.on_player(q, |f| { f.hl.potion.as_mut().unwrap().count -= 1; f.pot_sync(); f.amount_for(me, h, mult) });
            let mx = self.units[0].mx;
            self.take_heal(amt, mx);
            break;
        }
    }

    /// Resurrection: a living teammate with the Charm revives fallen player p, once a fight
    fn revive(&mut self, p: usize) -> bool {
        for q in 0..self.players() {
            if q == p || self.units[self.unit_of(q)].hp <= 0.0 { continue; }
            let amt = self.on_player(q, |f| {
                let Some((heal, cut, turns)) = f.ctx.kit.revive else { return None };
                if f.revive_used { return None; }
                f.revive_used = true;
                Some((f.amount_for(p, (heal, 0.0), 1.0), cut, turns))
            });
            let Some((amt, cut, turns)) = amt else { continue };
            self.on_player(p, |f| { f.units[0].hp = amt.min(f.units[0].mx); f.calm = (turns, cut); f.hp_sync(); });
            return true;
        }
        false
    }

    /// Damage over time and burning on monster gi that player p put there tick with p's numbers.
    fn tick_of(&mut self, gi: usize) {
        for p in 0..self.players() {
            let has = self.units[gi].burn.as_ref().map_or(false, |b| b.by == p && b.turns > 0) || self.units[gi].dots.iter().any(|d| d.by == p);
            if !has { continue; }
            self.activate(p);
            if self.units[gi].burn.as_ref().map_or(false, |b| b.by == p) { self.tick_burn(gi); }
            self.tick_dots(gi);
        }
        self.activate_living();
    }

    /// end of a monster's turn: its statuses count down once, every player's auras that wait for it act
    fn end_monster(&mut self, gi: usize) {
        self.activate_living();
        let first = self.me();
        self.end_foe(gi);
        for p in 0..self.players() {
            if p == first || self.units[self.unit_of(p)].hp <= 0.0 || self.units[gi].hp <= 0.0 { continue; }
            self.activate(p);
            self.foe_auras(gi);
        }
        self.activate_living();
    }

    /// players who have just fallen leave the turn order and the map
    fn bury(&mut self) {
        for p in 0..self.players() {
            let i = self.unit_of(p);
            if self.units[i].hp > 0.0 || self.units[i].t >= 1e17 || (self.players() > 1 && self.revive(p)) { continue; }
            let i = self.unit_of(p);
            self.park(i);
            if let Some(g) = self.guest.as_mut() { g.player_gone(p); }
        }
        self.activate_living();
    }
}

/// `players`: (Techniques in slot order, Charms) of each. `offsets`: where each stands from the stage's start grid when
/// there is more than one (TbGamePlayModeInfo.TeamPosOffset). `turns` is the stage's limit, counted as in a solo fight.
#[allow(clippy::too_many_arguments)]
pub fn run_party(m: &Model, sc: &mut Scratch, players: &[(Vec<i32>, Vec<i32>)], offsets: &[(i32, i32)], stage: usize, seed: u32, turns: i32) -> Result<TeamResult, String> {
    let seats: Vec<Seat> = players.iter().map(|p| Seat { m, order: &p.0, charms: &p.1 }).collect();
    run_party_from(&seats, sc, offsets, stage, seed, turns, None, false)
}

/// One player of a team: their character (each with the same stage in the same place), Techniques in slot order and Charms.
#[derive(Clone, Copy)]
pub struct Seat<'a> { pub m: &'a Model, pub order: &'a [i32], pub charms: &'a [i32] }

/// The same with the HP each player comes in with (`from`; 0 = fallen in an earlier room, takes no part) and with or without their Fantomons.
#[allow(clippy::too_many_arguments)]
pub fn run_party_from(players: &[Seat], sc: &mut Scratch, offsets: &[(i32, i32)], stage: usize, seed: u32, turns: i32, from: Option<&[f64]>, pet: bool) -> Result<TeamResult, String> {
    let m = players[0].m;
    if !m.surv || !m.guests.contains_key(&stage) { return Err("team fights need a stage with arena monster behaviour and survival rules".into()); }
    let count = players.len();
    sc.fights += 1;
    let mut f = Fight::new(m, sc, players[0].order, players[0].charms, stage, seed);
    let mut spare: Vec<Fight> = players.iter().map(|p| Fight::new(p.m, sc, p.order, p.charms, stage, seed)).collect();
    let mut slot = vec![0usize];
    if count > 1 {
        let at = |o: (i32, i32)| (m.player_pos.0 + o.0, m.player_pos.1 + o.1);
        let body = m.player_body.clone();
        for p in 0..count {
            let mut u = if p == 0 { f.units[0].clone() } else { spare[p].units[0].clone() };
            let want = at(offsets[p % offsets.len()]);
            if p == 0 { f.units[0].x = -100; f.units[0].y = -100; }          // not on the map while its own grid is looked for
            let (x, y) = f.free_spot(&body, want.0, want.1).ok_or("no free grid for a team member")?;
            u.x = x; u.y = y;
            if p == 0 { f.units[0] = u; } else { slot.push(f.units.len()); f.units.push(u); }
        }
    }
    let spots: Vec<(i32, i32)> = slot.iter().map(|&i| (f.units[i].x, f.units[i].y)).collect();
    f.guest = GuestLink::at(m, stage, seed, &spots);
    for s in spare.iter_mut() { s.guest = None; }
    f.party = Some(Box::new(Party { spare, slot, active: 0 }));
    for p in 0..count {
        f.activate(p);
        f.anchor = f.ctx.kit.anchor.map_or(0, |a| a.0);
        f.stage_start(players[p].order, players[p].charms);
        f.effect_start(&[], m.stages[stage].stype.as_str());
        f.kit_start();
        if let Some(hp) = from { f.units[0].hp = hp[p].min(f.units[0].mx).max(0.0); }
    }
    f.activate(0);
    for p in 0..count {
        if from.is_none_or(|hp| hp[p] > 0.0) { continue; }
        let i = f.unit_of(p);
        f.park(i);
        if let Some(g) = f.guest.as_mut() { g.player_gone(p); }
    }
    let mut n = vec![0i32; count];
    let own_turns = m.stages[stage].own_turns;
    let mut missed = 0;
    loop {
        if own_turns && n.iter().copied().max().unwrap_or(0) >= turns { break; }
        f.activate_living();
        if !f.anyone_up() { break; }
        f.turn = n[f.me()] + 1;
        f.guest_flush();
        if f.cleared() { break; }
        let mut gi = 0;
        for i in 1..f.units.len() { if f.units[i].t < f.units[gi].t { gi = i; } }
        if !own_turns {
            let (mut sum, mut live) = (0i64, 0i64);
            for (i, u) in f.units.iter().enumerate() { if u.own.is_none() && !u.minion && (i == 0 || u.hp > 0.0) { sum += u.round as i64; live += 1; } }
            if (sum + 1 + live - 1) / live > turns as i64 { break; }
        }
        // a player's own turn, or a summon's: its owner becomes unit 0 first
        let player = (0..count).find(|&p| f.unit_of(p) == gi);
        if let Some(p) = player { f.activate(p); f.turn = n[p] + 1; gi = 0; }
        else if let Some(o) = f.units[gi].own.as_ref().map(|o| o.owner) { f.activate(o); f.turn = n[o] + 1; }
        f.stage_turn();
        f.now = f.units[gi].t; { let g = &mut f.units[gi]; g.t += g.interval; g.round += 1; }
        if player.is_none() && f.units[gi].r_left > 0 { f.units[gi].r_left -= 1; if f.units[gi].r_left == 0 { let ki = f.units[gi].kind; f.units[gi].resil = true; f.units[gi].bar = m.stages[stage].kinds[ki].bar0; } }
        let round = f.units[gi].round;
        f.my_turn = player.is_some(); if player.is_none() { f.units[gi].stance = None; }
        if f.units[gi].own.is_some() { f.unit_turn(sc, gi); f.bury(); continue; }
        if player.is_none() {
            let summoned = f.units.iter().any(|u| u.own.is_some() && !u.gone);
            if summoned || f.units[gi].taunt_by.is_some() { f.hide_for(gi); } else { for p in 0..count { let i = f.unit_of(p); if f.units[i].hp > 0.0 { f.units[i].hid = false; } } }
        }
        let ready: Vec<usize> = (0..f.units[gi].skills.len()).filter(|&k| { let s = &f.units[gi].skills[k]; round - s.last > s.cd }).collect();
        let budget = f.move_of(gi);
        if player.is_none() {          // a monster
            if f.units[gi].hp <= 0.0 { f.end_turn(gi); continue; }
            f.tick_of(gi);
            let lost = { let g = &mut f.units[gi]; g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0.0; if g.ctrl_acc >= 1.0 { g.ctrl_acc -= 1.0; true } else { false } };
            if lost { f.guest_skip(gi); f.emit("thaw", gi, -1, false, 0.0, 1.0); if f.units[gi].hp > 0.0 { f.end_monster(gi); } f.bury(); continue; }
            if !f.guest_plays(gi) { return Err("a monster without arena behaviour is on the map".into()); }
            f.guest_turn(gi, budget);
            f.end_monster(gi);
            f.bury();
            continue;
        }
        let p = f.me();
        f.guest_host_turn();
        if f.units[0].hp > 0.0 {
            f.my_turn_play(sc, ready, budget, round, n[p], &mut missed, pet);
            n[p] += 1;
            if f.me() == p && f.calm.0 > 0 { f.calm.0 -= 1; }
        }
        if f.me() == p && f.shadow { if f.units.iter().any(|o| o.side != 0 && o.hp > 0.0) { f.units[0].hp = 0.0; } else { f.shadow = false; } }
        f.bury();
    }
    let cleared = f.cleared();
    let mut members = vec![];
    for p in 0..count {
        f.activate(p);
        if let Some(id) = f.conv { if f.units[0].hp > 0.0 && !f.units.iter().any(|o| o.side != 0 && o.hp > 0.0) { let back: f64 = f.units[0].shields.iter().filter(|s| s.id == id).map(|s| s.amount.trunc()).sum(); let u = &mut f.units[0]; u.hp = u.mx.min(u.hp + back); } }          // Soul Protection
        members.push(Member { dealt: f.dealt, taken: f.taken, hp: f.units[0].hp.max(0.0), max_hp: f.units[0].mx });
    }
    Ok(TeamResult { cleared, turns: n.into_iter().max().unwrap_or(0), members })
}
