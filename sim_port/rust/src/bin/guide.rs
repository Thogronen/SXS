//! `guide <input.json>`: the plan-from-my-account reply (see planner/guide.rs).
fn main() {
    let path = std::env::args().nth(1).expect("input json file");
    println!("{}", sxs_sim::planner::guide::guide_json(&std::fs::read_to_string(path).expect("read input")));
}
