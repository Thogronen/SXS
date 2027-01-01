exec(open("patch.py", encoding="utf-8").read().split("# each store says how to free itself")[1].split("reg(\"src/badges.rs\",\"static KEPT:\"")[0])
for f, decl, name, var in [
    ("src/badges.rs", "static SEEN: RefCell<(HashMap<Vec<u64>", "relic odds (seen ids)", "SEEN"),
    ("src/badges.rs", "static EMPTY:", "relic odds (empty)", "EMPTY"),
    ("src/planner/combat.rs", "static KEPT: RefCell<HashMap<GroundKey", "fight grounds", "KEPT"),
    ("src/planner/combat.rs", "static KEPT: RefCell<HashMap<(u32, GroundKey)", "fight ground answers", "KEPT"),
    ("src/planner/strength.rs", "static SCORED:", "dungeon scores", "SCORED"),
    ("src/planner/strength.rs", "static KEPT: std::cell", "cabinet", "KEPT"),
]:
    reg(f, decl, name, var)
f = "src/planner/yplay.rs"
t = open(f, encoding="utf-8").read()
old = '''crate::meter::note("shared: relic weights",'''
assert t.count(old) == 1
t = t.replace(old, '''crate::meter::note("shared: relic sets same", || *self.same.write().unwrap() = Default::default());
    crate::meter::note("shared: relic draw ids", || *self.made.write().unwrap() = Default::default());
    ''' + old)
open(f, "w", encoding="utf-8").write(t)
