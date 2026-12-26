import argparse
import json
import sys
from contextlib import closing
from datetime import date
from pathlib import Path

from . import engine, generator, load, report


def main(argv=None):
    p = argparse.ArgumentParser(prog="regtrace", description="Test transactions and program documents against regulations")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="write synthetic data with planted exceptions")
    g.add_argument("--out", required=True)
    g.add_argument("--seed", type=int, default=7)
    r = sub.add_parser("run", help="run every test and write the workpaper")
    r.add_argument("data")
    r.add_argument("--as-of", required=True, type=date.fromisoformat)
    r.add_argument("--out", required=True)
    r.add_argument("--sample-seed", default="1")
    r.add_argument("--fail-on-exceptions", action="store_true", help="exit with code 2 if any test has exceptions")
    a = p.parse_args(argv)

    if a.cmd == "generate":
        generator.generate(a.out, a.seed)
        print(f"Synthetic data written to {a.out}")
        return 0
    try:
        catalog = engine.load_catalog()
        program = json.loads((Path(a.data) / "program.json").read_text(encoding="utf-8"))
        with closing(load.load(a.data, catalog, a.as_of.isoformat())) as db:
            results = engine.run_tests(db, catalog, a.sample_seed)
        traced = engine.trace(program, catalog, results)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    report.write(a.out, catalog, results, traced, a.as_of.isoformat(), a.sample_seed)
    for t, x in results.items():
        print(f"{t}  {x['status']:<11} {x['exceptions']:>3} of {x['population']:<5} {x['title']}")
    print(f"{len(traced['gaps'])} mapping gaps. Workpaper: {Path(a.out) / 'workpaper.xlsx'}")
    return 2 if a.fail_on_exceptions and any(x["exceptions"] for x in results.values()) else 0
