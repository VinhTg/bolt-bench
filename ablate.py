"""Paired comparison of search settings: ablate.py ARM CASE SEED SECONDS MODES THETA"""
import json, os, sys, time
from finals_core import optimizer as o
from finals_core.checker import check_solution
from finals_core.pipeline import choose_theta, solve_order, THETA_SHARE
from finals_core.schema import load_instance, rotate_instance
ARMS = {"base": {}, "t1": {"THREADS_PER_NEST": 1}, "short": {"SECONDS_PER_PIECE": 0.1, "NEST_S": (4.0, 13.0)},
        "fresh3": {"FRESH_NESTS": 3}, "focus": {"EXPLORE_UNTIL": 0.35}}
arm, case, seed, seconds, modes, theta_arg = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), sys.argv[5].split(","), sys.argv[6]
for k, v in ARMS[arm].items():
    assert hasattr(o, k); setattr(o, k, v)
for mode in modes:
    t = time.perf_counter(); inst = load_instance(f"finals_data/{case}.json"); theta, start = 0.0, []
    if theta_arg == "auto":
        theta, start = choose_theta(inst, mode, time_s=THETA_SHARE * seconds, seed=seed)
        inst = rotate_instance(inst, theta)
    res = solve_order(inst, mode, profile="max", seed=seed, time_budget_s=seconds - (time.perf_counter() - t), start=start)
    doc = json.loads(json.dumps(res.best.solution.to_output_json()))
    r = check_solution(inst, doc, mode, strict=True)
    print("ROW " + json.dumps({"arm": arm, "case": case, "mode": mode, "seed": seed, "theta": theta, "valid": r.ok, "eta": r.metrics["order_efficiency_pct"],
          "area": inst.order_area, "wall": round(time.perf_counter() - t, 1), "nests": res.engine["n_nests"], "cpus": os.cpu_count()}), flush=True)
os._exit(0)
