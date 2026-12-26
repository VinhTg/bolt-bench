"""Compare spyrrow builds through finals_core (run from the root of the main branch checkout).

throughput: bench_engine.py tp  <case> <mode> <out.json> name=dir ...
quality:    bench_engine.py q   <case> <mode> <ratio> <seeds> <seconds> <out.json> name=dir ...
All arms of one seed run side by side (2 at a time), each in its own process.
"""
import json, os, subprocess, sys, threading, time
sys.path.insert(0, os.getcwd())


def ratio(text):
    return {t.split(":")[0]: int(t.split(":")[1]) for t in text.split(",")}


def child(kind, case, mode, rat, seed, seconds, workers, extra):
    from finals_core.nesting import spyrrow_engine as E
    from finals_core.schema import load_instance
    inst = load_instance(f"finals_data/{case}.json")
    row = {"case": case, "mode": mode, "ratio": rat, "seed": seed, "workers": workers}
    if kind == "q":
        r = E.nest_marker(inst, E.NestRequest(ratio(rat), mode, seconds, seed=seed, workers=workers, spyrrow_kwargs=extra or None))
        row.update(eff=100 * r.efficiency, engine_s=r.meta["spyrrow_s"], attempts=r.meta["attempts"], module=r.meta["engine_info"]["module"])
        if seed == 0:   # warm start: the result must not get longer and must pass the strict checker again
            c = E.nest_marker(inst, E.NestRequest(ratio(rat), mode, 3, seed=seed, workers=workers, continue_from=r))
            row["warm_eff"] = 100 * c.efficiency
    else:
        sp = E._load_spyrrow()
        items = [sp.Item(s.item_id, [tuple(v) for v in inst.piece(s.size, s.piece_id).vertices], s.demand, [float(a) for a in s.angles])
                 for s in E.build_specs(inst, ratio(rat), mode)]
        q, ev, stop = sp.ProgressQueue(detailed=True, max_events=1000000), [], threading.Event()
        cfg = sp.StripPackingConfig(min_items_separation=0.01, total_computation_time=int(seconds), num_workers=workers, seed=seed, early_termination=False)
        sol = sp.StripPackingInstance("tp", float(inst.W), items).solve(cfg, q)
        ev = [e for e in q.drain_events() if isinstance(e, sp.SeparationResultEvent)]
        n, t = sum(e.total_evals for e in ev), sum(e.elapsed_seconds for e in ev)
        row.update(evals=n, sep_s=t, evals_per_s=n / t, dropped=q.dropped_events, density=100 * sol.density)
    print(json.dumps(row))


def spawn(arm, *a, extra=None):
    env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "PYTHONUTF8": "1", "FINALS_SPYRROW_DIR": arm[1]}
    return subprocess.Popen([sys.executable, os.path.abspath(__file__), "child", *map(str, a), json.dumps(extra or {})], env=env, stdout=subprocess.PIPE, text=True)


def collect(arm, p, rows, out):
    o, _ = p.communicate()
    if p.returncode or not o.strip():
        rows.append({"arm": arm[0], "failed": p.returncode})
    else:
        rows.append({"arm": arm[0], **json.loads(o.strip().splitlines()[-1])})
    print(json.dumps(rows[-1]), flush=True)
    json.dump(rows, open(out, "w"))


def main(v):
    if v[0] == "child":
        return child(v[1], v[2], v[3], v[4], int(v[5]), float(v[6]), int(v[7]), json.loads(v[8]))
    rows = []
    if v[0] == "tp":
        case, mode, out, arms = v[1], v[2], v[3], [a.split("=", 1) for a in v[4:]]
        for workers in (1, 2):
            for seed in range(3):
                for arm in (arms if seed % 2 else arms[::-1]):   # alone on the machine, order alternates
                    collect(arm, spawn(arm, "tp", case, mode, "S:1,M:1,L:1,XL:1", seed, 5, workers), rows, out)
    else:
        case, mode, rat, seeds, seconds, out, arms = *v[1:7], [a.split("=", 1) for a in v[7:]]
        for seed in range(int(seeds)):
            for i in range(0, len(arms), 2):
                run = [(a, spawn(a, "q", case, mode, rat, seed, seconds, 2)) for a in arms[i:i + 2]]
                for a, p in run:
                    collect(a, p, rows, out)
    return int(any("failed" in r for r in rows))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
