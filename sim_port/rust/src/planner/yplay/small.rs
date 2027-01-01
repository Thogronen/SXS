/// How often the solver gave no answer, and how often one it is not certain of.
pub static FAILED: AtomicU64 = AtomicU64::new(0);
pub static SHORT: AtomicU64 = AtomicU64::new(0);
/// What a solved step tells the next one: the price of every stock on every day, of every limit and order of upgrades, and what moved.
#[derive(Default)]
pub struct Hint { stock: HashMap<(u32, u32), f64>, order: HashMap<[u32; 5], f64>, limit: HashMap<[i64; 3], f64>, moved: HashSet<[u32; 4]>, used: HashSet<(u32, u32)> }
impl Hint {
    pub fn write(&self, path: &str) {
        let mut o = String::new(); use std::fmt::Write; for (k, v) in &self.stock { let _ = writeln!(o, "s {} {} {v:e}", k.0, k.1); } for (k, v) in &self.order { let _ = writeln!(o, "o {} {} {} {} {} {v:e}", k[0], k[1], k[2], k[3], k[4]); }
        for (k, v) in &self.limit { let _ = writeln!(o, "l {} {} {} {v:e}", k[0], k[1], k[2]); } for k in &self.moved { let _ = writeln!(o, "m {} {} {} {}", k[0], k[1], k[2], k[3]); } for k in &self.used { let _ = writeln!(o, "u {} {}", k.0, k.1); } std::fs::write(path, o).unwrap();
    }
    pub fn read(path: &str) -> Self {
        let mut h = Hint::default(); for l in std::fs::read_to_string(path).unwrap().lines() { let v: Vec<&str> = l.split(' ').collect(); let u = |k: usize| v[k].parse::<u32>().unwrap(); let i = |k: usize| v[k].parse::<i64>().unwrap(); let f = || v[v.len() - 1].parse::<f64>().unwrap();
            match v[0] { "s" => { h.stock.insert((u(1), u(2)), f()); } "o" => { h.order.insert([u(1), u(2), u(3), u(4), u(5)], f()); } "l" => { h.limit.insert([i(1), i(2), i(3)], f()); } "m" => { h.moved.insert([u(1), u(2), u(3), u(4)]); } _ => { h.used.insert((u(1), u(2))); } } } h
    }
}
impl Hint { pub fn join(&mut self, o: Hint) { self.used.extend(o.used); } }
impl Problem {
    pub fn hint_of(&self, x: &[f64], y: &[f64]) -> Hint { self.hint(x, y) }
    /// Entries by column, each (column, row) once.
    pub fn tidy(&mut self) { let at = &mut self.at; at.sort_by_key(|x| (x.0, x.1)); at.dedup_by(|b, a| (a.0, a.1) == (b.0, b.1) && { a.2 += b.2; true }); }
    pub fn worth(&self, x: &[f64]) -> f64 { self.obj.iter().zip(x).map(|(a, b)| a * b).sum() }
    /// Solve with these columns; `to`: the row each row is counted in (none = left out). x of every column, price of every row kept.
    fn part(&self, on: &[bool], to: &[u32], nr: usize, rl: &[f64], ru: &[f64]) -> Result<(Vec<f64>, Vec<f64>, usize, usize, usize), String> {
        let cols: Vec<usize> = (0..self.lo.len()).filter(|c| on[*c]).collect(); let (mut start, mut index, mut value): (Vec<i32>, Vec<i32>, Vec<f64>) = (vec![], vec![], vec![]); let mut k = 0; let at = &self.at; let mut one: Vec<(u32, f64)> = vec![];
        for c in &cols { start.push(index.len() as i32); while k < at.len() && (at[k].0 as usize) < *c { k += 1; } one.clear();
            while k < at.len() && at[k].0 as usize == *c { let t = to[at[k].1 as usize]; if t != u32::MAX { one.push((t, at[k].2)); } k += 1; }
            one.sort_by_key(|x| x.0); one.dedup_by(|b, a| a.0 == b.0 && { a.1 += b.1; true }); for (t, v) in &one { if v.abs() > 1e-12 { index.push(*t as i32); value.push(*v); } } } start.push(index.len() as i32);
        let (mut sr, mut sc) = (vec![1.0f64; nr], vec![1.0f64; cols.len()]); let size = |x: f64| if x > 0.0 { 1.0 / x.sqrt() } else { 1.0 };
        { let mut big = vec![0.0f64; nr]; for (i, v) in index.iter().zip(&value) { let b = &mut big[*i as usize]; *b = b.max(v.abs()); } for (s, b) in sr.iter_mut().zip(big) { if b > 0.0 { *s = 1.0 / b; } } }
        for _ in 0..6 {
            let mut top = vec![0.0f64; nr]; for c in 0..cols.len() { for e in start[c] as usize..start[c + 1] as usize { let t = &mut top[index[e] as usize]; *t = t.max(value[e].abs() * sr[index[e] as usize] * sc[c]); } } for (s, t) in sr.iter_mut().zip(top) { *s *= size(t); }
            for c in 0..cols.len() { let t = (start[c] as usize..start[c + 1] as usize).map(|e| value[e].abs() * sr[index[e] as usize] * sc[c]).fold(0.0, f64::max); sc[c] *= size(t); }
        }
        for c in 0..cols.len() { for e in start[c] as usize..start[c + 1] as usize { value[e] *= sr[index[e] as usize] * sc[c]; } }
        let col = |v: &[f64], up: bool| -> Vec<f64> { cols.iter().zip(&sc).map(|(c, q)| if up { v[*c] * q } else { v[*c] / q }).collect() }; let row = |v: &[f64]| -> Vec<f64> { v.iter().zip(&sr).map(|(a, b)| a * b).collect() };
        let (status, _, cv, rd) = highs::maximise(&col(&self.obj, true), &col(&self.lo, false), &col(&self.hi, false), &row(rl), &row(ru), &start, &index, &value, 3000.0)?; if status != "solved" { SHORT.fetch_add(1, Relaxed); }
        let mut x = vec![0.0; self.lo.len()]; for (k, c) in cols.iter().enumerate() { x[*c] = cv[k] * sc[k]; } Ok((x, rd.iter().zip(&sr).map(|(a, b)| a * b).collect(), cols.len(), nr, value.len()))
    }
    fn hint(&self, x: &[f64], y: &[f64]) -> Hint {
        let mut h = Hint::default(); for (r, (d, i)) in self.list.iter().enumerate() { if y[r] != 0.0 { h.stock.insert((*d as u32, *i as u32), y[r]); } }
        for (k, key) in self.lkey.iter().enumerate() { h.limit.insert(*key, y[self.nr + k]); } for (k, key) in self.okey.iter().enumerate() { if y[self.nc + k] > 1e-7 { h.order.insert(*key, y[self.nc + k]); } }
        for (k, key) in self.mkey.iter().enumerate() { if x[self.nu + k] > 1e-4 { h.moved.insert(*key); } } let rc = self.prices(y); let mut pay: Vec<(f64, usize)> = (0..self.nu).filter(|c| x[*c].abs() <= 1e-6 && rc[*c] > 1e-5 && self.hi[*c] > 1e-9).map(|c| (rc[c], c)).collect(); pay.sort_by(|a, b| b.0.total_cmp(&a.0)); pay.truncate(40_000); let pay: HashSet<usize> = pay.into_iter().map(|x| x.1).collect(); for (c, d, u) in &self.uses { if x[*c].abs() > 1e-6 || pay.contains(c) { h.used.insert((*d as u32, *u as u32)); } } h
    }
    /// The worth of one more of each column at these prices.
    fn prices(&self, y: &[f64]) -> Vec<f64> { let mut rc = self.obj.clone(); for (c, r, v) in &self.at { rc[*c as usize] -= v * y[*r as usize]; } rc }
    pub fn solve_full(&self, hint: Option<&Hint>) -> (Vec<f64>, Hint) {
        let n = self.lo.len(); let to: Vec<u32> = (0..self.rl.len() as u32).collect(); let mut on: Vec<bool> = (0..n).map(|c| c >= self.nu || self.lo[c] < -1e-9).collect(); for c in &self.own { on[*c] = true; } if let Some(h) = hint { for (c, d, u) in &self.uses { if h.used.contains(&(*d as u32, *u as u32)) { on[*c] = true; } } }
        loop { let (x, y, a, b, e) = self.part(&on, &to, to.len(), &self.rl, &self.ru).unwrap(); let rc = self.prices(&y); let mut more = 0; let mut miss = 0.0; for c in 0..n { if !on[c] && rc[c] > 1e-5 && self.hi[c] > 1e-9 { on[c] = true; more += 1; miss += rc[c]; } }
            eprintln!("  full: {a} columns, {b} rows, {e} entries, worth {:.4}, {more} more pay ({miss:.3})", self.worth(&x)); if more == 0 || self.nr > 0 { return { let h = self.hint(&x, &y); (x, h) }; } }
    }
    /// Every rule kept, fewer choices. `days`: only moves by so many days (0 = also out of the plan); none = all. `tol`: with a hint,
    /// only what its prices say loses less than this. `uses`: also the purchases are chosen so, else all that is done now.
    pub fn solve_fewer(&self, hint: Option<&Hint>, tol: f64, uses: bool, days: &[i64], rounds: usize) -> (Vec<f64>, Hint) {
        let (n, r) = (self.lo.len(), self.rl.len()); let to: Vec<u32> = (0..r as u32).collect(); let nd = self.list.iter().map(|x| x.0).max().unwrap() + 1;
        let mut on: Vec<bool> = (0..n).map(|c| c >= self.nu + self.moves || (c < self.nu && self.lo[c] < -1e-9)).collect(); for c in &self.own { on[*c] = true; }
        for (k, key) in self.mkey.iter().enumerate() { let (t, b) = (self.mfrom[k] as i64, key[3] as i64); let by = if b >= nd as i64 { 0 } else { b - t }; on[self.nu + k] = days.is_empty() || days.contains(&by) || (t >= nd as i64 && by < 0); }
        if let Some(h) = hint {
            let mut y = vec![0.0; r]; for (k, (d, i)) in self.list.iter().enumerate() { y[k] = h.stock.get(&(*d as u32, *i as u32)).copied().unwrap_or(0.0); } for (k, key) in self.lkey.iter().enumerate() { y[self.nr + k] = h.limit.get(key).copied().unwrap_or(0.0); } for (k, key) in self.okey.iter().enumerate() { y[self.nc + k] = h.order.get(key).copied().unwrap_or(0.0); }
            let rc = self.prices(&y); for (k, key) in self.mkey.iter().enumerate() { on[self.nu + k] &= rc[self.nu + k] > -tol || h.moved.contains(key); }
            let own: HashSet<usize> = self.own.iter().copied().collect(); for (c, d, u) in &self.uses { if own.contains(c) { continue; } let was = h.used.contains(&(*d as u32, *u as u32)); on[*c] = was || rc[*c] > 1e-5 && self.hi[*c] > 1e-9 || if uses { rc[*c] < -1e-5 && self.lo[*c] < -1e-9 } else { self.lo[*c] < -1e-9 }; }
        }
        let count = |on: &[bool]| (on[..self.nu].iter().filter(|x| **x).count(), on[self.nu..self.nu + self.moves].iter().filter(|x| **x).count()); let mut round = 0;
        loop {
            round += 1; let t1 = std::time::Instant::now(); let (x, y, _, _, _) = self.part(&on, &to, r, &self.rl, &self.ru).unwrap(); let (a, b) = count(&on);
            let rc = self.prices(&y); let (mut more, mut miss) = (0, 0.0); for c in 0..self.nu + self.moves { if !on[c] { let w = if rc[c] > 1e-5 && self.hi[c] > 1e-9 { rc[c] * self.hi[c].min(1e3) } else if rc[c] < -1e-5 && self.lo[c] < -1e-9 { -rc[c] * -self.lo[c] } else { 0.0 }; if w > 1e-5 { if round < rounds { on[c] = true; } more += 1; miss += w; } } }
            eprintln!("  round {round}: {a} purchases, {b} moves, worth {:.4}, {:.1} s; {more} more pay (at most {miss:.3})", self.worth(&x), t1.elapsed().as_secs_f64()); if round >= rounds || more == 0 { let h = self.hint(&x, &y); return (x, h); }
        }
    }
    /// One stretch of days [a, z) by itself: everything before and after stays as it is, what is in stock at its end too. Every rule
    /// kept. First with what is done now and what paid last time, then with what would pay at the prices found.
    pub fn solve_days(&self, a: usize, z: usize, hint: Option<&Hint>, rounds: usize, most: usize) -> (Vec<f64>, Vec<f64>, String) {
        let (n, r) = (self.lo.len(), self.rl.len()); let nd = self.list.iter().map(|x| x.0).max().unwrap() + 1; let t0 = std::time::Instant::now(); let inside = |d: usize| a <= d && d < z;
        let day_of: HashMap<usize, usize> = self.list.iter().enumerate().map(|(k, x)| (k, x.0)).collect(); let mut can = vec![true; n];
        for (c, d, _) in &self.uses { can[*c] = inside(*d); } for (k, key) in self.mkey.iter().enumerate() { let (t, b) = (self.mfrom[k], key[3] as usize); can[self.nu + k] = (inside(t) || (t >= nd && z >= nd)) && (inside(b) || (b >= nd && z >= nd)); }
        let mut end = vec![false; n]; for (c, d, _) in &self.carry { end[*c] = true; can[*c] = inside(*d) && (*d + 1 < z || z >= nd); }
        let mut first = vec![usize::MAX; n]; for (c, k, _) in &self.at { if let Some(d) = day_of.get(&(*k as usize)) { let f = &mut first[*c as usize]; *f = (*f).min(*d); } }       // what goes over and what happens by itself: by the day of its row
        for c in 0..n { if (c < self.nu || c >= self.nu + self.moves) && !end[c] && first[c] != usize::MAX { can[c] &= inside(first[c]); } }
        // what comes in on the first day after the stretch has no place in it: such a column stays out
        for (c, k, v) in &self.at { if (*c as usize) < self.nu && *v != 0.0 { if let Some(d) = day_of.get(&(*k as usize)) { if !inside(*d) { can[*c as usize] = false; } } } }
        let mut on: Vec<bool> = (0..n).map(|c| can[c] && (c >= self.nu || self.lo[c] < -1e-9)).collect(); for c in &self.own { on[*c] = can[*c]; }
        if let Some(h) = hint { for (c, d, u) in &self.uses { if can[*c] && h.used.contains(&(*d as u32, *u as u32)) { on[*c] = true; } } }
        let mut told = String::new(); let mut round = 0; let mut last = (vec![0.0; n], vec![0.0; r]);      // nothing changed: always allowed
        loop {
            round += 1; let mut to = vec![u32::MAX; r]; let (mut rl, mut ru) = (vec![], vec![]); let mut has = vec![false; r]; for (c, k, _) in &self.at { if on[*c as usize] { has[*k as usize] = true; } } for k in 0..r { if has[k] { to[k] = rl.len() as u32; rl.push(self.rl[k]); ru.push(self.ru[k]); } }
            let (x, ys, cols, rows, _) = match self.part(&on, &to, rl.len(), &rl, &ru) { Ok(x) => x, Err(e) => { FAILED.fetch_add(1, Relaxed); told += &e; return (last.0, last.1, told); } }; let y: Vec<f64> = (0..r).map(|k| if to[k] == u32::MAX { 0.0 } else { ys[to[k] as usize] }).collect();
            told += &format!("{cols} columns {rows} rows worth {:.4} at {:.0} s; ", self.worth(&x), t0.elapsed().as_secs_f64()); if round >= rounds { return (x, y, told); } last = (x.clone(), y.clone());
            let rc = self.prices(&y); let mut pay: Vec<(f64, usize)> = (0..self.nu).filter(|c| can[*c] && !on[*c] && rc[*c] > 1e-5 && self.hi[*c] > 1e-9).map(|c| (rc[c] * self.hi[c].min(1e3), c)).collect(); pay.sort_by(|a, b| b.0.total_cmp(&a.0)); told += &format!("{} pay; ", pay.len()); if pay.is_empty() { return (x, y, told); } for (_, c) in pay.into_iter().take(most) { on[c] = true; }
        }
    }
    /// The same answer from a far smaller problem. Days on which a stock's price did not change count as one, only the orders
    /// of upgrades that had a price are kept, and only what the prices say may pay stays free. After every solve all that was left
    /// out is checked against the answer: what is broken or would pay comes in, until nothing much does.
    pub fn solve_small(&self, hint: Option<&Hint>, tol: f64, rounds: usize) -> (Vec<f64>, Hint) {
        let (n, r) = (self.lo.len(), self.rl.len()); let none = Hint::default(); let h = hint.unwrap_or(&none); let t0 = std::time::Instant::now();
        // the rows of each item in order of days, and the column that carries each to the next
        let mut carry: HashMap<(usize, usize), usize> = HashMap::new(); for (c, d, i) in &self.carry { carry.insert((*d, *i), *c); } let is_carry: HashSet<usize> = self.carry.iter().map(|x| x.0).collect();
        let mut chain: BTreeMap<usize, Vec<(usize, usize)>> = BTreeMap::new(); for (k, (d, i)) in self.list.iter().enumerate() { chain.entry(*i).or_default().push((*d, k)); } for v in chain.values_mut() { v.sort(); }
        let mut y0 = vec![0.0; r]; for (k, (d, i)) in self.list.iter().enumerate() { y0[k] = h.stock.get(&(*d as u32, *i as u32)).copied().unwrap_or(0.0); } for (k, key) in self.lkey.iter().enumerate() { y0[self.nr + k] = h.limit.get(key).copied().unwrap_or(0.0); } for (k, key) in self.okey.iter().enumerate() { y0[self.nc + k] = h.order.get(key).copied().unwrap_or(0.0); }
        // a cut: the stock of that evening is looked at
        let mut cut = vec![false; self.nr]; for v in chain.values() { for (q, (d, k)) in v.iter().enumerate() { let no_carry = !carry.contains_key(&(*d, self.list[*k].1)); cut[*k] = no_carry || q + 1 == v.len() || if hint.is_some() { let (a, b) = (y0[*k], y0[v[q + 1].1]); (a - b).abs() > 1e-3 * a.abs().max(b.abs()) } else { let c = carry[&(*d, self.list[*k].1)]; self.lo[c] > -1e-9 }; } }
        let mut keep: Vec<bool> = (0..r).map(|k| k < self.nc || k >= self.no || (hint.is_some() && y0[k] > 1e-6)).collect();
        let rc = self.prices(&y0); let mut on: Vec<bool> = (0..n).map(|c| !is_carry.contains(&c) && (c >= self.nu + self.moves || if hint.is_some() { (rc[c] > -tol && self.hi[c] > 1e-9) || (rc[c] < tol && self.lo[c] < -1e-9) } else { c >= self.nu || self.lo[c] < -1e-9 })).collect();
        for c in &self.own { on[*c] = true; } for (k, key) in self.mkey.iter().enumerate() { if h.moved.contains(key) { on[self.nu + k] = true; } } for (c, d, u) in &self.uses { if h.used.contains(&(*d as u32, *u as u32)) { on[*c] = true; } }
        let mut round = 0;
        loop {
            round += 1; let t1 = std::time::Instant::now(); let mut to = vec![u32::MAX; r]; let (mut rl, mut ru): (Vec<f64>, Vec<f64>) = (vec![], vec![]);
            for v in chain.values() { let mut open = false; for (_, k) in v { if !open { rl.push(0.0); ru.push(0.0); open = true; } to[*k] = rl.len() as u32 - 1; if cut[*k] { open = false; } } }
            for k in self.nr..r { if keep[k] { to[k] = rl.len() as u32; rl.push(self.rl[k]); ru.push(self.ru[k]); } }
            for (c, d, i) in &self.carry { let _ = (d, i); on[*c] = false; } for v in chain.values() { for (d, k) in v { if cut[*k] { if let Some(c) = carry.get(&(*d, self.list[*k].1)) { on[*c] = true; } } } }
            let (mut x, ys, a, b, e) = self.part(&on, &to, rl.len(), &rl, &ru).unwrap(); let y: Vec<f64> = (0..r).map(|k| if to[k] == u32::MAX { 0.0 } else { ys[to[k] as usize] }).collect();
            // what was left out: stocks of the other evenings
            let mut act = vec![0.0; r]; for (c, k, v) in &self.at { if !is_carry.contains(&(*c as usize)) { act[*k as usize] += v * x[*c as usize]; } }
            let (mut cuts, mut short) = (0, 0.0f64);
            for v in chain.values() { let mut s = 0.0; let mut worst: Option<(f64, usize)> = None; for (d, k) in v { s += act[*k]; let Some(&c) = carry.get(&(*d, self.list[*k].1)) else { s = 0.0; continue }; if cut[*k] { s = x[c]; if let Some((w, q)) = worst.take() { cut[q] = true; cuts += 1; short = short.max(w); } continue; }
                x[c] = s; let size = 1e-3 * (1.0 + self.lo[c].abs().min(1e9)); let w = (self.lo[c] - s).max(s - self.hi[c]) / size; if w > 1.0 { if worst.is_none_or(|z| w > z.0) { worst = Some((w, *k)); } } else if let Some((w, q)) = worst.take() { cut[q] = true; cuts += 1; short = short.max(w); } } }
            let mut orders = 0; for k in self.nc..self.no { if !keep[k] && act[k] > self.ru[k] + 1e-3 { keep[k] = true; orders += 1; } }
            let rc = self.prices(&y); let (mut more, mut miss) = (0, 0.0); for c in 0..self.nu + self.moves { if !on[c] { let w = if rc[c] > 1e-5 && self.hi[c] > 1e-9 { rc[c] * self.hi[c].min(1e3) } else if rc[c] < -1e-5 && self.lo[c] < -1e-9 { -rc[c] * -self.lo[c] } else { 0.0 }; if w > 1e-5 { on[c] = true; more += 1; miss += w; } } }
            eprintln!("  round {round}: {a} columns, {b} rows, {e} entries, worth {:.4}, {:.1} s; broken: {cuts} stocks (worst {short:.0}), {orders} orders; {more} more pay (at most {miss:.3})", self.worth(&x), t1.elapsed().as_secs_f64());
            if round >= rounds || cuts + orders + more == 0 { eprintln!("  {:.1} s in all", t0.elapsed().as_secs_f64()); let h = self.hint(&x, &y); return (x, h); }
        }
    }
}
