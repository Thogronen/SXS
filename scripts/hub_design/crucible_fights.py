"""The seven Crucible of Hieromon bosses as fights for the set search. python crucible_fights.py <out dir>  -> scen.json, rules_surv.json (sim_port itself is only read).
Their real skills, bodies and element cards; stats at the search's own monster level. Skills the engine can't read (summons, scattered hits) are listed in scen.json `scen_dropped`."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); D = os.path.abspath(sys.argv[1]); os.makedirs(D, exist_ok=True); sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, 'sim_port')); sys.argv = ['export_data.py', '--scen']
import export_data as X
X.OUT = D; X.SCEN_STAGES = {f'crucible: {7000 + i}': 7000 + i for i in range(7)}
X.main(); print(os.listdir(D))
