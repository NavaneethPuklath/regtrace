"""Run the SQL tests, compare them with sampling, and roll results up to controls, risks and requirements."""
import json
from collections import defaultdict
from pathlib import Path

from . import sampling

HERE = Path(__file__).parent


def load_catalog():
    return json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))


def run_tests(db, catalog, seed=1):
    results = {}
    for test_id, title in catalog["tests"].items():
        rows = [dict(r) for r in db.execute((HERE / "sql" / f"{test_id}.sql").read_text(encoding="utf-8"))]
        for r in rows:
            r["result"] = {0: "PASS", 1: "EXCEPTION", None: "NOT_DUE"}[r.pop("exception")]
            if r["result"] != "EXCEPTION":
                r["detail"] = ""
        due = {r["item"]: r["result"] == "EXCEPTION" for r in rows if r["result"] != "NOT_DUE"}
        found = sum(due.values())
        n = sampling.sample_size(len(due))
        picked = sampling.pick(due, n, f"{seed}:{test_id}")
        in_sample = sum(due[i] for i in picked)
        results[test_id] = {
            "title": title, "rows": rows, "population": len(due), "not_due": len(rows) - len(due), "exceptions": found,
            "status": "NO_DATA" if not due else "EXCEPTIONS" if found else "PASS",
            "sample": picked, "sample_exceptions": in_sample,
            "sample_upper": sampling.upper_bound(len(due), n, in_sample) if due else None,
            "miss_chance": sampling.chance_of_missing(len(due), found, n) if found else None,
        }
    return results


def _worst(statuses):
    for s in ("EXCEPTIONS", "NOT_TESTED", "NO_DATA"):
        if s in statuses:
            return s
    return "PASS" if statuses else "NOT_TESTED"


def trace(program, catalog, results):
    """Follow process -> risk -> control -> requirement -> test, and list the places where the chain breaks."""
    reqs, risks, controls = catalog["requirements"], program["risks"], program["controls"]
    for cid, c in controls.items():
        unknown = [x for x in c["requirements"] if x not in reqs] + [x for x in c["risks"] if x not in risks]
        if c["process"] not in program["processes"]:
            unknown.append(c["process"])
        if unknown:
            raise ValueError(f"control {cid} points to unknown IDs: {unknown}")

    req_status = {r: _worst([results[t]["status"] for t in v["tests"]]) for r, v in reqs.items()}
    control_status = {c: _worst([req_status[r] for r in v["requirements"]]) for c, v in controls.items()}
    rows = [{"process": program["processes"][c["process"]], "control_id": cid, "control": c["name"], "owner": c["owner"],
             "nist_csf": c["nist_csf"], "risks": "; ".join(risks[r] for r in c["risks"]),
             "requirement": reqs[r]["summary"] if r else "", "citation": reqs[r]["citation"] if r else "",
             "tests": ", ".join(reqs[r]["tests"]) if r else "", "status": req_status[r] if r else "NOT_TESTED"}
            for cid, c in controls.items() for r in (c["requirements"] or [None])]

    used_reqs = {r for c in controls.values() for r in c["requirements"]}
    used_risks = {r for c in controls.values() for r in c["risks"]}
    same = defaultdict(list)
    for cid, c in controls.items():
        if c["requirements"]:
            same[(c["process"], frozenset(c["risks"]), frozenset(c["requirements"]))].append(cid)
    gaps = [("Requirement with no control", r, reqs[r]["summary"]) for r in reqs if r not in used_reqs]
    gaps += [("Requirement with no test", r, v["summary"]) for r, v in reqs.items() if not v["tests"]]
    gaps += [("Risk with no control", r, name) for r, name in risks.items() if r not in used_risks]
    gaps += [("Control with no requirement", c, v["name"]) for c, v in controls.items() if not v["requirements"]]
    gaps += [("Possible duplicate controls", " + ".join(g), " / ".join(controls[c]["name"] for c in g))
             for g in same.values() if len(g) > 1]
    return {"rows": rows, "gaps": gaps, "requirement_status": req_status, "control_status": control_status}
