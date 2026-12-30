import re
def sub(f,old,new):
    t=open(f,encoding="utf-8").read();assert t.count(old)==1,(f,old,t.count(old));open(f,"w",encoding="utf-8").write(t.replace(old,new))
open("src/meter.rs","w").write('''//! Measuring only: what each store holds, from what freeing it gives back.
use std::{cell::{Cell, RefCell}, collections::BTreeMap, sync::{atomic::{AtomicIsize, AtomicUsize}, Mutex}};
pub static LIVE: AtomicIsize = AtomicIsize::new(0);
pub static TAKEN: AtomicUsize = AtomicUsize::new(0);
pub static HELD_BY: Mutex<BTreeMap<&'static str, isize>> = Mutex::new(BTreeMap::new());
thread_local!(pub static NET: Cell<isize> = const { Cell::new(0) });
thread_local!(static STORES: RefCell<Vec<(&'static str, fn())>> = const { RefCell::new(Vec::new()) });
pub fn register(name: &'static str, free: fn()) { STORES.with(|s| { let mut s = s.borrow_mut(); if !s.iter().any(|x| x.0 == name) { s.push((name, free)); } }); }
pub fn note(name: &'static str, free: impl FnOnce()) { let b = NET.with(|n| n.get()); free(); let got = b - NET.with(|n| n.get()); *HELD_BY.lock().unwrap().entry(name).or_insert(0) += got; }
pub fn release() { for (n, f) in STORES.with(|s| s.take()) { note(n, f); } }
''')
sub("src/lib.rs","pub mod pool;","pub mod pool;\npub mod meter;")
# the pool counts
f="src/pool.rs"
sub(f,"        if l.size() > TOP || l.align() > 16 { return System.alloc(l); }\n        let (k, size) = kind(l.size());",
"""        if l.size() > TOP || l.align() > 16 { count(l.size() as isize); crate::meter::TAKEN.fetch_add(l.size(), Relaxed); return System.alloc(l); }
        let (k, size) = kind(l.size());
        count(size as isize);""")
sub(f,"                m.at = p; m.left = lot;","                m.at = p; m.left = lot; crate::meter::TAKEN.fetch_add(lot, Relaxed);")
sub(f,"        if l.size() > TOP || l.align() > 16 { return System.dealloc(p, l); }\n        let (k, _) = kind(l.size());",
"""        if l.size() > TOP || l.align() > 16 { count(-(l.size() as isize)); crate::meter::TAKEN.fetch_sub(l.size(), Relaxed); return System.dealloc(p, l); }
        let (k, size) = kind(l.size());
        count(-(size as isize));""")
sub(f,"pub struct Pool;","use std::sync::atomic::Ordering::Relaxed;\nfn count(by: isize) { crate::meter::LIVE.fetch_add(by, Relaxed); let _ = crate::meter::NET.try_with(|n| n.set(n.get() + by)); }\n\npub struct Pool;")
# each store says how to free itself
def reg(f,decl,name,var,nth=0):
    L=open(f,encoding="utf-8").read().split("\n")
    i=[k for k,x in enumerate(L) if decl in x][nth]
    if "thread_local! {" in L[i] and L[i].rstrip().endswith("{"):
        ind=len(L[i])-len(L[i].lstrip());j=next(k for k in range(i+1,len(L)) if L[k].rstrip()==" "*ind+"}")
    else: j=i
    call=f'crate::meter::register("{name}", || {var}.with(|c| drop(c.take())));'
    if len(L[i])-len(L[i].lstrip())==0:          # a module's store: said where it is used
        u=next(k for k in range(j+1,len(L)) if f"{var}.with" in L[k]); L.insert(u,"    "+call)
    else: L.insert(j+1," "*(len(L[i])-len(L[i].lstrip()))+call)
    open(f,"w",encoding="utf-8").write("\n".join(L))
reg("src/badges.rs","static KEPT:","relic odds (odds)","KEPT")
reg("src/badges.rs","static DISTS:","relic odds (dists)","DISTS")
reg("src/planner/combat.rs","static CACHE: RefCell<HashMap<(usize, String)","best gear pairs","CACHE")
reg("src/planner/combat.rs","static WORN_CACHE","worn gear","WORN_CACHE")
reg("src/planner/combat.rs","static CACHE: RefCell<HashMap<RelicKey","relics at a level","CACHE")
reg("src/planner/grid_gate.rs","static EVAL_CACHE","fight results","EVAL_CACHE")
reg("src/planner/refine.rs","static SEEN","refine curves","SEEN")
reg("src/planner/strength.rs","static SEEN: std::cell::RefCell<HashMap<Key, Vec<(String","class levels","SEEN")
reg("src/planner/strength.rs","static SHARED","affinity points","SHARED")
t=open("src/planner/yplay.rs",encoding="utf-8").read().split("\n")
i=next(k for k,x in enumerate(t) if x.startswith("impl Default for Kept"))
t.insert(i,'''impl Kept { pub fn release(&self) {
    crate::meter::note("shared: relic sets drawn", || *self.drawn.write().unwrap() = Default::default());
    crate::meter::note("shared: Power answers", || for s in &self.power { *s.write().unwrap() = Default::default(); });
    crate::meter::note("shared: relic weights", || *self.weights.write().unwrap() = Default::default());
} }''')
open("src/planner/yplay.rs","w",encoding="utf-8").write("\n".join(t))
