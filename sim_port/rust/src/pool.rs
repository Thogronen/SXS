//! A memory pool per thread, for programs whose threads all make many short-lived small things (the year plan's search:
//! the system's own allocator made twelve threads slower than one). Blocks come in sizes of 16 bytes to 256 KB, four
//! steps to a doubling; a freed one goes to the freeing thread's list and is used again. Larger ones go to the system.
//! Memory in the pool is not given back before the program ends; what a thread leaves behind when it ends (or hands over,
//! `share`) is used by the others.
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::UnsafeCell;
use std::ptr::null_mut;
use std::sync::Mutex;

const TOP: usize = 256 * 1024;
const KINDS: usize = 64;
const LOT: usize = 1 << 20;

/// What no thread holds: per size a stack of lists (the second word of a list's first block is the next list), and a stack of
/// unused ends of lots (their first two words: the next one, and how long this one is).
struct Stash { lists: [*mut u8; KINDS], ends: *mut u8 }
unsafe impl Send for Stash {}
static STASH: Mutex<Stash> = Mutex::new(Stash { lists: [null_mut(); KINDS], ends: null_mut() });

struct Lists { free: [*mut u8; KINDS], at: *mut u8, left: usize }
impl Lists {
    fn hand_over(&mut self) {
        let Ok(mut s) = STASH.lock() else { return };
        for k in 0..KINDS { let p = self.free[k]; if !p.is_null() { unsafe { *(p as *mut *mut u8).add(1) = s.lists[k]; } s.lists[k] = p; self.free[k] = null_mut(); } }
        if self.left >= 64 { unsafe { *(self.at as *mut *mut u8) = s.ends; *(self.at as *mut usize).add(1) = self.left; } s.ends = self.at; }
        self.at = null_mut(); self.left = 0;
    }
    /// A block from the stash, with the rest of its list for the next ones; else an unused end that is long enough.
    unsafe fn take(&mut self, k: usize, size: usize) -> *mut u8 {
        let Ok(mut s) = STASH.lock() else { return null_mut() };
        let p = s.lists[k];
        if !p.is_null() { s.lists[k] = *(p as *mut *mut u8).add(1); self.free[k] = *(p as *mut *mut u8); return p; }
        let e = s.ends;
        if !e.is_null() && *(e as *mut usize).add(1) >= size { s.ends = *(e as *mut *mut u8); self.left = *(e as *mut usize).add(1); self.at = e; }
        null_mut()
    }
}
impl Drop for Lists { fn drop(&mut self) { self.hand_over(); } }
/// Lets the other threads use what this one has freed.
pub fn share() { let _ = MINE.try_with(|m| unsafe { (*m.get()).hand_over() }); }
thread_local!(static MINE: UnsafeCell<Lists> = const { UnsafeCell::new(Lists { free: [null_mut(); KINDS], at: null_mut(), left: 0 }) });

/// The list a size belongs to, and the size of the blocks in it (a multiple of 16).
fn kind(size: usize) -> (usize, usize) {
    if size <= 64 { let k = size.max(1).div_ceil(16); return (k - 1, k * 16); }
    let e = (usize::BITS - 1 - (size - 1).leading_zeros()) as usize; // 2^e < size <= 2^(e+1)
    let step = 1usize << (e - 2);
    let q = (size - (1 << e)).div_ceil(step);
    (4 + (e - 6) * 4 + q - 1, (1 << e) + q * step)
}

pub struct Pool;
unsafe impl GlobalAlloc for Pool {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        if l.size() > TOP || l.align() > 16 { return System.alloc(l); }
        let (k, size) = kind(l.size());
        MINE.try_with(|m| {
            let m = &mut *m.get();
            let p = m.free[k];
            if !p.is_null() { m.free[k] = *(p as *mut *mut u8); return p; }
            if m.left < size { let p = m.take(k, size); if !p.is_null() { return p; } }
            if m.left < size {
                let lot = LOT.max(size);
                let p = System.alloc(Layout::from_size_align_unchecked(lot, 16));
                if p.is_null() { return p; }
                m.at = p; m.left = lot;
            }
            let p = m.at;
            m.at = p.add(size); m.left -= size;
            p
        }).unwrap_or_else(|_| System.alloc(Layout::from_size_align_unchecked(size, 16)))      // the thread is ending
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        if l.size() > TOP || l.align() > 16 { return System.dealloc(p, l); }
        let (k, _) = kind(l.size());
        let _ = MINE.try_with(|m| { let m = &mut *m.get(); *(p as *mut *mut u8) = m.free[k]; m.free[k] = p; });
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn every_size_fits_its_block_and_blocks_are_used_again() {
        let mut last = (0, 0);
        for s in 1..=TOP {
            let (k, b) = kind(s);
            assert!(b >= s && b % 16 == 0 && k < KINDS && (b - s) * 4 <= s.max(64), "{s}: {k} {b}");
            assert!(k == last.0 && b == last.1 || k == last.0 + 1 && b > last.1 || s == 1, "{s}");
            last = (k, b);
        }
        unsafe {
            let l = Layout::from_size_align(100, 8).unwrap();
            let a = Pool.alloc(l); let b = Pool.alloc(l);
            assert!(a != b && a as usize % 16 == 0);
            a.write_bytes(7, 100); b.write_bytes(9, 100);
            assert_eq!((*a.add(99), *b), (7, 9));
            Pool.dealloc(a, l);
            assert_eq!(Pool.alloc(l), a);
        }
    }
    #[test]
    fn what_a_thread_leaves_behind_is_used_again() {
        let l = Layout::from_size_align(200_000, 8).unwrap();
        let make = move || { let v: Vec<usize> = (0..20).map(|_| unsafe { Pool.alloc(l) } as usize).collect(); for p in &v { unsafe { (*p as *mut u8).write_bytes(1, 200_000); Pool.dealloc(*p as *mut u8, l); } } v };
        let one = std::thread::spawn(make).join().unwrap(); let two = std::thread::spawn(make).join().unwrap();
        assert!(two.iter().filter(|p| one.contains(p)).count() >= 15);
    }
}
