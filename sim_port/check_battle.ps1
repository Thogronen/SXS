# All parity checks of the Rust battle engine (core, builders, tier list, pets, region checks, WASM). From C:\Github\SXS.
# Recordings come from Python: engine\test\cases.json, builds.json, search_cases.json (python scripts\engine_export.py / search_export.py)
# and sim_port\data\battle_rec\*.json (python sim_port\record_battle\rec_*.py (usage: python rec_tier.py <out.json>), written from scripts\battle_sim.py / pet_model.py / region_sim.py).
$x = "sim_port\rust\target\release"
& $x\battle_parity.exe engine\data\rules.json engine\test\cases.json
& $x\game_parity.exe engine\data\game.json engine\data\rules.json engine\test\builds.json
& $x\tier_parity.exe engine\data\game.json engine\data\rules.json sim_port\data\battle_rec\tier_rec.json
& $x\pets_parity.exe engine\data\game.json sim_port\data\pets.json engine\data\rules.json sim_port\data\battle_rec\pets_rec.json
& $x\region_parity.exe engine\data\game.json engine\data\rules.json sim_port\data\battle_rec\region_rec.json sim_port\data\battle_rec\ent_rec.json
& $x\search_parity.exe engine\data\search.json engine\data\rules.json engine\test\search_cases.json $args
node sim_port\js\node_battle_wasm_test.mjs
node sim_port\js\node_petrun_wasm_test.mjs
node engine\test\compare_rust_game.mjs
python sim_port\js\check_xfx.py sim_port\data\battle_rec\pet_xfx_ref.json
node sim_port\js\node_badges_wasm_test.mjs
