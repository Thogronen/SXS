// battle_cli <game.json> <rules.json> [pets.json] (pets.json: no partners, op petrun available) : reads one JSON request per line from stdin, prints one response per line.
use std::io::BufRead;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| std::fs::read_to_string(p).unwrap();
    let pets = a.get(3).map(|p| rd(p));
    let mut api = match &pets { Some(p) => sxs_sim::api::Api::new_with_pets(&rd(&a[1]), &rd(&a[2]), Some(p)), None => sxs_sim::api::Api::new(&rd(&a[1]), &rd(&a[2])) };
    for line in std::io::stdin().lock().lines() { let l = line.unwrap(); if !l.trim().is_empty() { println!("{}", api.handle(&l)); } }
}
