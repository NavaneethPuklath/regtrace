"""Synthetic credit union data with planted exceptions and tricky items that must NOT be flagged."""
import csv
import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

from .dates import add_business_days, business_date
from .load import TABLES

START, DAYS = date(2026, 7, 1), 92  # third quarter of 2026
AS_OF = date(2026, 12, 15)

PROGRAM = {
    "processes": {"P1": "Cash transaction reporting", "P2": "Suspicious activity reporting", "P3": "Electronic transfer disputes",
                  "P4": "Cyber incident response", "P5": "Security governance"},
    "risks": {"R1": "Large cash activity is not reported", "R2": "Suspicious activity is reported late",
              "R3": "Members lose access to disputed funds", "R4": "Regulators learn of incidents late",
              "R5": "The security program misses a required area", "R6": "Identity theft is not detected",
              "R7": "Branch staff are harmed in a robbery"},
    "controls": {
        "C01": {"name": "Daily cash aggregation report", "process": "P1", "risks": ["R1"], "requirements": ["CTR-REPORT", "CTR-TIME"], "owner": "BSA Operations", "nist_csf": "GV.OC-03"},
        "C02": {"name": "Branch manager review of large cash", "process": "P1", "risks": ["R1"], "requirements": ["CTR-REPORT", "CTR-TIME"], "owner": "Branch Operations", "nist_csf": "GV.OC-03"},
        "C03": {"name": "SAR deadline tracker", "process": "P2", "risks": ["R2"], "requirements": ["SAR-TIME"], "owner": "BSA Operations", "nist_csf": "GV.OC-03"},
        "C04": {"name": "Dispute queue with provisional credit alerts", "process": "P3", "risks": ["R3"], "requirements": ["EFT-FIRST", "EFT-FINAL"], "owner": "Fraud Operations", "nist_csf": "GV.OC-03"},
        "C05": {"name": "Dispute closing checklist", "process": "P3", "risks": ["R3"], "requirements": ["EFT-REPORT", "EFT-CORRECT"], "owner": "Fraud Operations", "nist_csf": "GV.OC-03"},
        "C06": {"name": "NCUA notice step in the incident plan", "process": "P4", "risks": ["R4"], "requirements": ["CYBER-72H"], "owner": "Security Operations", "nist_csf": "RS.CO-02"},
        "C07": {"name": "Yearly security program review", "process": "P5", "risks": ["R5"], "requirements": ["SEC-PROGRAM", "BOARD-REPORT"], "owner": "Security Governance", "nist_csf": "GV.PO-02"},
        "C08": {"name": "Identity theft program review", "process": "P5", "risks": ["R6"], "requirements": ["ID-THEFT"], "owner": "Security Governance", "nist_csf": "GV.PO-02"},
        "C09": {"name": "Monthly policy formatting check", "process": "P5", "risks": ["R5"], "requirements": [], "owner": "Security Governance", "nist_csf": "GV.PO-02"},
    },
}

DOCUMENTS = {
    "security_program": [
        ("Office protection", "748.0(b)(1)", "Every office has cameras, alarms, dual control of cash and a yearly robbery drill. Security staff review each office once a year and record the results."),
        ("Member records", "748.0(b)(2)", "Member records are encrypted, access follows job role, and access is reviewed every quarter by the owner of each system."),
        ("Incident response", "748.0(b)(3)", "The response team contains unauthorized access, decides which members are affected, and sends notices under the incident plan."),
        ("Identifying offenders", "748.0(b)(4)", "Camera footage, access logs and teller records are kept so that police can identify people who commit crimes against the credit union."),
        ("Vital records", "748.0(b)(5)", "Vital records are copied every day to a second location, and a restore test is completed twice a year."),
    ],  # disposal, 748.0(c), is left out on purpose
    "identity_theft_program": [
        ("Red flags", "717.90(d)(2)(i)", "The program lists red flags for each covered account type, drawn from past fraud cases, alerts and regulator guidance."),
        ("Detection", "717.90(d)(2)(ii)", "Staff verify identity when accounts are opened, and systems flag address changes followed by requests for new cards."),
        ("Response", "717.90(d)(2)(iii)", "Staff may contact the member, change passwords, close the account, or decide that no response is needed and record why."),
        ("Updates", "717.90(d)(2)(iv)", "The program owner updates the red flags every year and after any large fraud case or new product."),
        ("Approval", "717.90(e)(1)", "The board of directors approved the first written program, and the approval is recorded in the meeting minutes."),
        ("Oversight", "717.90(e)(2)", "The chief risk officer oversees the program and gives the board committee a written update each year."),
        ("Training", "717.90(e)(3)", "Branch, call center and fraud staff complete training when hired and each year after that. Completion is tracked."),
        ("Service providers", "717.90(e)(4)", "To be completed."),  # heading with no content, on purpose
    ],
}


def _iso(d):
    return d.isoformat() if d else ""


def _bd(d, n):
    return add_business_days(d, n)


def generate(folder, seed=7):
    rng = random.Random(seed)
    folder = Path(folder)
    (folder / "documents").mkdir(parents=True, exist_ok=True)
    data = {t: [] for t in TABLES}
    planted = {t: [] for t in ("CTR-01", "CTR-02", "SAR-01", "EFT-01", "EFT-02", "EFT-03", "EFT-04", "CYB-01")}
    planted["DOC-01"], planted["DOC-02"], planted["DOC-03"] = ["748.0(c)"], ["717.90(e)(4)"], []
    day = lambda: START + timedelta(days=rng.randrange(DAYS))
    members = [f"M{i:05d}" for i in rng.sample(range(100000), 900)]
    used = set()

    def cash(member, d, direction, dollars):
        data["cash"].append([f"T{len(data['cash']) + 1:06d}", member, f"B{rng.randrange(1, 13):02d}", _iso(d), direction, f"{dollars:.2f}"])

    # Cash. A member never repeats on a day, so totals are known in advance.
    def fresh():
        while True:
            m, d = rng.choice(members), day()
            if (m, business_date(d)) not in used:
                used.add((m, business_date(d)))
                return m, d

    for _ in range(3000):
        cash(*fresh(), rng.choice(["in", "out"]), rng.randrange(2000, 480000) / 100)
    for i in range(90):
        m, d = fresh()
        direction = rng.choice(["in", "out"])
        if i % 3 == 0:  # two smaller transactions that only cross the line together
            cash(m, d, direction, 6000 + rng.randrange(3000))
            cash(m, d, direction, 4500 + rng.randrange(3000))
        else:
            cash(m, d, direction, 10000.01 + rng.randrange(9000))
        b = business_date(d)
        if i < 4:
            planted["CTR-01"].append(f"{m} {b} {direction}")
            continue
        late = i in (4, 5, 6)
        data["ctr"].append([f"CTR{i:04d}", m, _iso(b), direction, _iso(b + timedelta(days=rng.randrange(16, 30) if late else rng.randrange(2, 16)))])
        if late:
            planted["CTR-02"].append(f"CTR{i:04d}")
    for _ in range(10):
        m, d = fresh()
        cash(m, d, "in", 10000)     # exactly $10,000 is not "more than"
        m, d = fresh()
        cash(m, d, "in", 7000)      # cash in and cash out are not added together
        cash(m, d, "out", 7000)

    # Suspicious activity cases
    for i in range(140):
        d, known, case = day(), rng.random() < 0.7, f"SAR{i:04d}"
        if i >= 110:
            data["sar_cases"].append([case, _iso(d), int(known), "no_file", ""])
            continue
        if i < 3:
            d = min(d, START + timedelta(days=60))  # keeps late filings before the testing date
        limit = 30 if known else 60
        wait = rng.randrange(limit + 1, limit + 20) if i < 3 else rng.randrange(5, limit + 1)
        data["sar_cases"].append([case, _iso(d), int(known), "file", _iso(d + timedelta(days=wait))])
        if i < 3:
            planted["SAR-01"].append(case)

    # Electronic transfer error claims
    for i in range(420):
        claim, d = f"EFT{i:04d}", day()
        new, pos, foreign, unauthorized = (int(rng.random() < p) for p in (0.1, 0.5, 0.05, 0.6))
        if i < 18:  # planted cases use the shorter 45-day limit, so they are overdue by the testing date
            new = pos = foreign = 0
        amount = rng.randrange(6000, 250000) / 100
        first = _bd(d, 20 if new else 10)
        last = d + timedelta(days=90 if new or pos or foreign else 45)
        bad_credit, bad_final = i < 5, 5 <= i < 8
        credit = credit_amount = None
        if bad_credit or bad_final or rng.random() < 0.5:
            credit = _bd(first, rng.randrange(1, 6)) if bad_credit and i < 3 else _bd(d, rng.randrange(3, 11))
            withheld = 60 if bad_credit and i >= 3 else 50 if unauthorized and rng.random() < 0.3 else 0
            credit_amount = f"{amount - withheld:.2f}"
            if bad_final:
                done = last + timedelta(days=rng.randrange(1, 15))
            else:
                done = first + timedelta(days=rng.randrange(8, (last - first).days + 1))
        else:
            done = d + timedelta(days=rng.randrange(1, (first - d).days + 1))
        if done > AS_OF:
            done = None  # still open, and not due yet
        found = done and int(rng.random() < 0.6)
        reported = done and _bd(done, rng.randrange(0, 4))
        corrected = _bd(done, rng.randrange(0, 2)) if found else None
        if done and 8 <= i < 14:
            reported = _bd(done, rng.randrange(4, 9))
            planted["EFT-03"].append(claim)
        if done and 14 <= i < 18:
            found, corrected = 1, _bd(done, rng.randrange(2, 6))
            planted["EFT-04"].append(claim)
        reported, corrected = (x if x and x <= AS_OF else None for x in (reported, corrected))
        if bad_credit:
            planted["EFT-01"].append(claim)
        if bad_final:
            planted["EFT-02"].append(claim)
        data["eft_claims"].append([claim, rng.choice(members), _iso(d), f"{amount:.2f}", unauthorized, new, pos, foreign,
                                   _iso(credit), credit_amount or "", _iso(done), "" if found is None else found,
                                   _iso(corrected), _iso(reported)])

    # Cyber incidents
    for i in range(9):
        believed = datetime.combine(day(), datetime.min.time()) + timedelta(minutes=rng.randrange(1440))
        reportable, late = i < 6, i == 0
        notified = believed + timedelta(minutes=rng.randrange(4321, 6000) if late else rng.randrange(120, 4321))
        data["incidents"].append([f"INC{i:03d}", int(reportable), believed.isoformat(), notified.isoformat() if reportable else ""])
        if late:
            planted["CYB-01"].append(f"INC{i:03d}")

    data["board_reports"] = [["BR1", "information_security", "2025-03-18"], ["BR2", "information_security", "2026-03-17"],
                             ["BR3", "identity_theft", "2026-05-19"]]

    for table, rows in data.items():
        with (folder / f"{table}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(TABLES[table])
            w.writerows(rows)
    for name, sections in DOCUMENTS.items():
        text = f"# {name.replace('_', ' ').capitalize()} (synthetic sample)\n"
        text += "".join(f"\n## {h}\n\nCovers: {c}\n\n{body}\n" for h, c, body in sections)
        (folder / "documents" / f"{name}.md").write_text(text, encoding="utf-8")
    (folder / "program.json").write_text(json.dumps(PROGRAM, indent=2) + "\n", encoding="utf-8")
    (folder / "expected.json").write_text(json.dumps(planted, indent=2) + "\n", encoding="utf-8")
