//! `strength`: Power of what the year calculator holds, asked line by line (see planner/strength.rs).
fn main() {
    let out = std::io::BufWriter::new(std::io::stdout().lock());
    sxs_sim::planner::strength::serve(std::io::stdin().lock(), out).expect("answer");
}
