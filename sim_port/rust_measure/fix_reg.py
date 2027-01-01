# a registration that landed inside thread_local! { } moves to just after the block (or to first use, at module level)
for f, var in [("src/planner/combat.rs","WORN_CACHE"), ("src/planner/grid_gate.rs","EVAL_CACHE"), ("src/planner/strength.rs","SHARED")]:
    L = open(f, encoding="utf-8").read().split("\n")
    i = next(k for k, x in enumerate(L) if "meter::register" in x and f"{var}.with" in x)
    call = L.pop(i).strip()
    end = next(k for k in range(i, len(L)) if L[k].strip() == "}")
    ind = len(L[end]) - len(L[end].lstrip())
    if ind == 0:
        u = next(k for k in range(end + 1, len(L)) if f"{var}.with" in L[k])
        L.insert(u, "    " + call)
    else:
        L.insert(end + 1, " " * ind + call)
    open(f, "w", encoding="utf-8").write("\n".join(L))
