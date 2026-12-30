// C ABI for the battle engine in the browser (JSON in, JSON out; see api.rs). Names start with sxsb_ so they sit beside wasm.rs.
//   sxsb_init(game_ptr,len, rules_ptr,len) -> 0     sxsb_call(req_ptr,len) -> response length; read at sxsb_result_ptr()
use crate::api::Api;
struct St { api: Api, out: Vec<u8> }
static mut ST: Option<St> = None;
#[allow(static_mut_refs)]
fn st() -> &'static mut St { unsafe { ST.as_mut().unwrap() } }
fn text<'a>(p: *const u8, n: usize) -> &'a str { unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(p, n)) } }
#[no_mangle] pub extern "C" fn sxsb_init(g: *const u8, gl: usize, r: *const u8, rl: usize) -> i32 {
    unsafe { ST = Some(St { api: Api::new(text(g, gl), text(r, rl)), out: vec![] }); } 0
}
/// Same as sxsb_init plus the pets bundle (sim_port\data\pets.json): enables the "petrun" op (planner mode, empty party).
#[no_mangle] pub extern "C" fn sxsb_init_pets(g: *const u8, gl: usize, r: *const u8, rl: usize, p: *const u8, pl: usize) -> i32 {
    unsafe { ST = Some(St { api: Api::new_with_pets(text(g, gl), text(r, rl), Some(text(p, pl))), out: vec![] }); } 0
}
#[no_mangle] pub extern "C" fn sxsb_call(p: *const u8, n: usize) -> usize {
    let s = st(); s.out = s.api.handle(text(p, n)).into_bytes(); s.out.len()
}
#[no_mangle] pub extern "C" fn sxsb_result_ptr() -> *const u8 { st().out.as_ptr() }
