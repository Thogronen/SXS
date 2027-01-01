//! Measuring only: what each store holds, from what freeing it gives back.
use std::{cell::{Cell, RefCell}, collections::BTreeMap, sync::{atomic::{AtomicIsize, AtomicUsize}, Mutex}};
pub static LIVE: AtomicIsize = AtomicIsize::new(0);
pub static PEAK: AtomicIsize = AtomicIsize::new(0);
pub static TAKEN: AtomicUsize = AtomicUsize::new(0);
pub static HELD_BY: Mutex<BTreeMap<&'static str, isize>> = Mutex::new(BTreeMap::new());
thread_local!(pub static NET: Cell<isize> = const { Cell::new(0) });
thread_local!(static STORES: RefCell<Vec<(&'static str, fn())>> = const { RefCell::new(Vec::new()) });
pub fn register(name: &'static str, free: fn()) { STORES.with(|s| { let mut s = s.borrow_mut(); if !s.iter().any(|x| x.0 == name) { s.push((name, free)); } }); }
pub fn note(name: &'static str, free: impl FnOnce()) { let b = NET.with(|n| n.get()); free(); let got = b - NET.with(|n| n.get()); *HELD_BY.lock().unwrap().entry(name).or_insert(0) += got; }
pub fn release() { for (n, f) in STORES.with(|s| s.take()) { note(n, f); } }
