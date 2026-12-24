// C ABI for the browser (no wasm-bindgen, no crates). Memory is exchanged through sxs_alloc buffers.
//   sxs_init(ptr,len)                 model JSON (UTF-8) -> 0 ok
//   sxs_run_jobs(jobs,n,out)          jobs: n x 11 i32 [order x4, charms x4, stage, seed, turns]; out: n f64 (damage)
//   sxs_recommend(mode,seed)          mode 0 quick, 1 fast, 2 thorough, 3 exact -> length of the JSON result; read at sxs_result_ptr()
use crate::search::{recommend, Runner};
use crate::{run_fight, Model, Scratch};

struct State { m: Model, sc: Scratch, result: Vec<u8> }
static mut STATE: Option<State> = None;
#[allow(static_mut_refs)]
fn st() -> &'static mut State { unsafe { STATE.as_mut().unwrap() } }

#[no_mangle] pub extern "C" fn sxs_alloc(n: usize) -> *mut u8 { let mut v = Vec::<u8>::with_capacity(n.max(8)); let p = v.as_mut_ptr(); std::mem::forget(v); p }
#[no_mangle] pub extern "C" fn sxs_free(p: *mut u8, n: usize) { unsafe { drop(Vec::from_raw_parts(p, 0, n.max(8))); } }
#[no_mangle] pub extern "C" fn sxs_init(ptr: *const u8, len: usize) -> i32 {
    let text = unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(ptr, len)) };
    unsafe { STATE = Some(State { m: Model::build(text), sc: Scratch::new(), result: vec![] }); }
    0
}
#[no_mangle] pub extern "C" fn sxs_run_jobs(jobs: *const i32, n: usize, out: *mut f64) {
    let s = st(); let j = unsafe { std::slice::from_raw_parts(jobs, n * 11) }; let o = unsafe { std::slice::from_raw_parts_mut(out, n) };
    for i in 0..n { let b = &j[i * 11..i * 11 + 11]; o[i] = run_fight(&s.m, &mut s.sc, &b[0..4], &b[4..8], b[8] as usize, b[9] as u32, b[10]).0; }
}
#[no_mangle] pub extern "C" fn sxs_recommend(mode: i32, seed: u32) -> usize {
    let s = st(); let name = ["quick", "fast", "thorough", "exact"][mode as usize];
    let mut rt = Runner::new(&s.m, 1);
    let r = recommend(&s.m, &mut rt, name, seed);
    let q = |v: &Vec<String>| format!("[{}]", v.iter().map(|x| format!("\"{}\"", x.replace('"', "'"))).collect::<Vec<_>>().join(","));
    let g = r.groups.iter().map(|(l, g)| format!("\"{}\":{{\"best_set\":{},\"order\":{},\"charms\":{},\"charm_gain\":{},\"score\":{}}}", l, q(&g.best_set), q(&g.order), q(&g.charms), g.charm_gain, g.score)).collect::<Vec<_>>().join(",");
    s.result = format!("{{\"fights\":{},\"groups\":{{{}}}}}", r.fights, g).into_bytes();
    s.result.len()
}
#[no_mangle] pub extern "C" fn sxs_result_ptr() -> *const u8 { st().result.as_ptr() }

// Standalone planner / cart optimizer exports (do NOT require sxs_init first).
static mut PLAN_RESULT: Vec<u8> = Vec::new();
#[allow(static_mut_refs)]
#[no_mangle] pub extern "C" fn sxs_plan_opt(days: u32, beam_width: usize) -> usize {
    let json = crate::planner::plan_opt_json(days, beam_width);
    unsafe {
        PLAN_RESULT = json.into_bytes();
        PLAN_RESULT.len()
    }
}
#[allow(static_mut_refs)]
#[no_mangle] pub extern "C" fn sxs_plan_opt_ex(days: u32, beam_width: usize, monthly_pass: i32) -> usize {
    let json = crate::planner::plan_opt_json_ex(days, beam_width, monthly_pass != 0);
    unsafe {
        PLAN_RESULT = json.into_bytes();
        PLAN_RESULT.len()
    }
}
/// Plan from the player's own account: request and reply are JSON (planner/guide.rs).
#[allow(static_mut_refs)]
#[no_mangle] pub extern "C" fn sxs_guide(ptr: *const u8, len: usize) -> usize {
    let input = unsafe { std::str::from_utf8(std::slice::from_raw_parts(ptr, len)).unwrap_or("{}") };
    let json = crate::planner::guide::guide_json(input);
    unsafe {
        PLAN_RESULT = json.into_bytes();
        PLAN_RESULT.len()
    }
}
#[allow(static_mut_refs)]
#[no_mangle] pub extern "C" fn sxs_cart_opt(lvs_ptr: *const i32, wood: f64, stone: f64, rolla: f64, days: u32, beam_width: usize) -> usize {
    let sl = unsafe { std::slice::from_raw_parts(lvs_ptr, 7) };
    let lvs = [sl[0].max(1) as usize, sl[1].max(1) as usize, sl[2].max(1) as usize,
               sl[3].max(1) as usize, sl[4].max(1) as usize, sl[5].max(1) as usize, sl[6].max(1) as usize];
    let json = crate::planner::cart_opt_json(lvs, wood, stone, rolla, days, beam_width);
    unsafe {
        PLAN_RESULT = json.into_bytes();
        PLAN_RESULT.len()
    }
}
#[allow(static_mut_refs)]
#[no_mangle] pub extern "C" fn sxs_plan_result_ptr() -> *const u8 { unsafe { PLAN_RESULT.as_ptr() } }
