"""One arm, one order, one seed, three modes. Every output is graded by the strict checker."""
import json, os, subprocess, sys, time
from pathlib import Path
from finals_core.checker import check_solution
from finals_core.schema import load_instance, rotate_instance
ROOT = Path(__file__).resolve().parent
arm, case, seed, budget = sys.argv[1:5]
theta_arg = {"theta0": "0", "theta_auto": "auto"}[arm]
env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "PYTHONUTF8": "1"}
rows, data, dest = [], ROOT / "finals_data" / f"{case}.json", ROOT / "out"
dest.mkdir(exist_ok=True)
for mode in ("one_way", "bundle_one_way", "free_180"):
    out, rep = (dest / f"{arm}__{case}__{mode}__s{seed}.{k}.json" for k in ("out", "report"))
    t = time.perf_counter()
    run = subprocess.run([sys.executable, "-m", "finals_core.pipeline", str(data), "--mode", mode, "--profile", "max", "--theta", theta_arg,
                          "--time-budget", budget, "--seed", seed, "--out", str(out), "--report", str(rep)], cwd=ROOT, env=env, timeout=float(budget) + 90)
    row = {"arm": arm, "case": case, "mode": mode, "seed": int(seed), "wall_s": round(time.perf_counter() - t, 1), "cpus": os.cpu_count(), "valid": False, "code": run.returncode}
    if out.exists():
        theta = json.loads(rep.read_text("utf-8"))["theta"]
        inst, doc = rotate_instance(load_instance(data), theta), json.loads(out.read_text("utf-8"))
        r = check_solution(inst, doc, mode, strict=True)
        row |= {"theta": theta, "valid": r.ok, "official_ok": check_solution(inst, doc, mode, strict=False).ok, "eta_pct": r.metrics.get("order_efficiency_pct"),
                "fabric_m": r.metrics.get("total_fabric_m"), "order_area": inst.order_area, "W": inst.W, "violations": [v.message for v in r.violations[:3]]}
    rows.append(row)
    print(json.dumps(row), flush=True)
    (dest / f"rows__{arm}__{case}__s{seed}.json").write_text(json.dumps(rows))
