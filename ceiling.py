"""Practical ceiling: all the time on one marker, best efficiency over time."""
import json, sys, time
from finals_core import optimizer
from finals_core.pipeline import _Run
from finals_core.schema import load_instance, rotate_instance
case, mode, theta, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
inst = rotate_instance(load_instance(f"finals_data/{case}.json"), theta)
run = _Run(inst, mode, None, profile="max", seed=0, custom_piece_angles=None, time_budget_s=seconds, progress=None, options=None)
s = optimizer.Search(run, seconds); key = s.proportional(6); s.scale = 1.0; trace = []
note = lambda: trace.append((round(run.elapsed()), round(100 * inst.ratio_area(dict(key)) / inst.W / s.entry(key).length, 2)))
s.loop(lambda: key, note)
row = {"case": case, "mode": mode, "theta": theta, "ratio": dict(key), "nests": s.entry(key).runs, "trace": trace}
print("CEILING " + json.dumps(row), flush=True)
