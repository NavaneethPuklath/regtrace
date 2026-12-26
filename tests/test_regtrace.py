import contextlib
import copy
import csv
import io
import json
import shutil
import tempfile
import unittest
from datetime import date
from math import comb
from pathlib import Path

from openpyxl import load_workbook

from regtrace import dates, engine, generator, load, report, sampling
from regtrace.cli import main

AS_OF = "2026-12-15"
CATALOG = engine.load_catalog()
COLUMNS = {t: list(c) for t, c in load.TABLES.items()}


def run(folder, as_of=AS_OF):
    with contextlib.closing(load.load(folder, CATALOG, as_of)) as db:
        return engine.run_tests(db, CATALOG)


class Folder(unittest.TestCase):
    """A data folder with empty tables. Each test adds only the rows it needs."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        generator.generate(self.dir, 1)
        for table in COLUMNS:
            self.put(table)

    def put(self, table, *rows):
        with (self.dir / f"{table}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, COLUMNS[table])
            w.writeheader()
            w.writerows(rows)

    def results(self, test_id, as_of=AS_OF):
        res = run(self.dir, as_of)
        return {r["item"]: r["result"] for r in res[test_id]["rows"]}


class Dates(unittest.TestCase):
    def test_holidays(self):
        self.assertIn(date(2026, 11, 26), dates.holidays(2026))   # Thanksgiving
        self.assertIn(date(2026, 5, 25), dates.holidays(2026))    # Memorial Day
        self.assertIn(date(2027, 7, 5), dates.holidays(2027))     # July 4 on a Sunday moves to Monday
        self.assertTrue(dates.is_business_day(date(2026, 7, 3)))  # July 4 on a Saturday does not move

    def test_business_days(self):
        self.assertEqual(dates.add_business_days(date(2026, 9, 3), 2), date(2026, 9, 8))  # Labor Day weekend
        self.assertEqual(dates.add_business_days(date(2026, 8, 3), 10), date(2026, 8, 17))
        self.assertEqual(dates.business_date(date(2026, 9, 5)), date(2026, 9, 8))


class Sampling(unittest.TestCase):
    def test_sample_size(self):
        self.assertEqual(sampling.sample_size(1_000_000), 59)  # the standard 95%/5% table value
        self.assertLess(sampling.sample_size(100), 59)
        self.assertEqual(sampling.sample_size(3), 3)
        self.assertEqual(sampling.sample_size(0), 0)

    def test_chance_of_missing(self):
        self.assertAlmostEqual(sampling.chance_of_missing(10, 1, 4), 0.6)
        self.assertEqual(sampling.chance_of_missing(10, 7, 4), 0)
        for population in (1, 7, 40):  # matches the exact formula everywhere
            for k in range(population + 1):
                for n in range(population + 1):
                    exact = comb(population - k, n) / comb(population, n)
                    self.assertAlmostEqual(sampling.chance_of_missing(population, k, n), exact, places=12)

    def test_upper_bound(self):
        self.assertEqual(sampling.upper_bound(20, 20, 2), 2)  # everything tested, nothing uncertain
        n = sampling.sample_size(400)
        self.assertLess(sampling.upper_bound(400, n, 0), 20)  # zero found supports a rate below 5%
        self.assertGreater(sampling.upper_bound(400, n, 1), 20)

    def test_pick_is_reproducible(self):
        items = [f"A{i}" for i in range(50)]
        self.assertEqual(sampling.pick(items, 9, "x"), sampling.pick(items[::-1], 9, "x"))
        self.assertNotEqual(sampling.pick(items, 9, "x"), sampling.pick(items, 9, "y"))


class Cash(Folder):
    def cash(self, *rows):
        self.put("cash", *[dict(txn_id=f"T{i}", member_id=m, branch="B1", date=d, direction=x, amount=a)
                           for i, (m, d, x, a) in enumerate(rows)])

    def test_ten_thousand_is_not_over(self):
        self.cash(("A", "2026-08-03", "in", "10000.00"), ("B", "2026-08-03", "in", "10000.01"))
        self.assertEqual(self.results("CTR-01"), {"B 2026-08-03 in": "EXCEPTION"})

    def test_adds_up_one_direction_only(self):
        self.cash(("A", "2026-08-03", "in", "6000"), ("A", "2026-08-03", "in", "4500"),
                  ("B", "2026-08-03", "in", "6000"), ("B", "2026-08-03", "out", "4500"))
        self.assertEqual(list(self.results("CTR-01")), ["A 2026-08-03 in"])

    def test_weekend_counts_on_monday(self):
        self.cash(("A", "2026-08-01", "in", "6000"), ("A", "2026-08-03", "in", "4500"))
        self.put("ctr", dict(ctr_id="C1", member_id="A", business_date="2026-08-03", direction="in", filed_date="2026-08-10"))
        self.assertEqual(self.results("CTR-01"), {"A 2026-08-03 in": "PASS"})

    def test_missing_ctr_not_due_yet(self):
        self.cash(("A", "2026-08-03", "in", "12000"))
        self.assertEqual(self.results("CTR-01", "2026-08-18"), {"A 2026-08-03 in": "NOT_DUE"})
        self.assertEqual(self.results("CTR-01", "2026-08-19"), {"A 2026-08-03 in": "EXCEPTION"})

    def test_ctr_day_15_and_16(self):
        row = dict(member_id="A", business_date="2026-08-03", direction="in")
        self.put("ctr", dict(row, ctr_id="C1", filed_date="2026-08-18"), dict(row, ctr_id="C2", filed_date="2026-08-19"))
        self.assertEqual(self.results("CTR-02"), {"C1": "PASS", "C2": "EXCEPTION"})


class Sar(Folder):
    def test_30_and_60_days(self):
        def case(i, known, filed, decision="file"):
            return dict(case_id=i, detected_date="2026-08-01", suspect_known=known, decision=decision, filed_date=filed)
        self.put("sar_cases", case("a", 1, "2026-08-31"), case("b", 1, "2026-09-01"), case("c", 0, "2026-09-30"),
                 case("d", 0, "2026-10-01"), case("e", 1, ""), case("f", 1, "", "no_file"))
        self.assertEqual(self.results("SAR-01"), {"a": "PASS", "b": "EXCEPTION", "c": "PASS", "d": "EXCEPTION", "e": "EXCEPTION"})


class Transfers(Folder):
    def claims(self, **claims):
        base = dict(member_id="A", received="2026-08-03", amount="500", unauthorized=0, new_account=0, pos=0, foreign_txn=0)
        self.put("eft_claims", *[dict(base, claim_id=k, **v) for k, v in claims.items()])

    def test_first_period(self):  # 10 business days from Aug 3 is Aug 17, 20 is Aug 31
        self.claims(decided=dict(determined="2026-08-17"), late=dict(determined="2026-08-18"),
                    credited=dict(credit_date="2026-08-17", credit_amount="500"),
                    late_credit=dict(credit_date="2026-08-18", credit_amount="500"),
                    new=dict(new_account=1, determined="2026-08-31"), new_late=dict(new_account=1, determined="2026-09-01"),
                    short=dict(credit_date="2026-08-10", credit_amount="450"),
                    withheld=dict(credit_date="2026-08-10", credit_amount="450", unauthorized=1),
                    too_much=dict(credit_date="2026-08-10", credit_amount="449.99", unauthorized=1))
        self.assertEqual(self.results("EFT-01"), {
            "decided": "PASS", "late": "EXCEPTION", "credited": "PASS", "late_credit": "EXCEPTION", "new": "PASS", "new_late": "EXCEPTION",
            "short": "EXCEPTION", "withheld": "PASS", "too_much": "EXCEPTION"})

    def test_extended_period(self):  # 45 days from Aug 3 is Sep 17, 90 is Nov 1
        self.claims(quick=dict(determined="2026-08-10"), day45=dict(determined="2026-09-17"),
                    day46=dict(determined="2026-09-18"), pos=dict(pos=1, determined="2026-11-01"),
                    pos_late=dict(pos=1, determined="2026-11-02"), open=dict())
        self.assertEqual(self.results("EFT-02"), {"day45": "PASS", "day46": "EXCEPTION", "pos": "PASS",
                                                  "pos_late": "EXCEPTION", "open": "EXCEPTION"})

    def test_report_and_correct(self):  # decided on a Friday
        done = dict(determined="2026-08-07", error_found=1)
        self.claims(ok=dict(done, reported="2026-08-12", corrected="2026-08-10"),
                    late=dict(done, reported="2026-08-13", corrected="2026-08-11"), never=done,
                    no_error=dict(determined="2026-08-07", error_found=0, reported="2026-08-07"))
        self.assertEqual(self.results("EFT-03"), {"ok": "PASS", "late": "EXCEPTION", "never": "EXCEPTION", "no_error": "PASS"})
        self.assertEqual(self.results("EFT-04"), {"ok": "PASS", "late": "EXCEPTION", "never": "EXCEPTION"})


class IncidentsAndDocuments(Folder):
    def test_72_hours(self):
        def inc(i, notified, reportable=1):
            return dict(incident_id=i, reportable=reportable, believed_at="2026-08-01T10:00", notified_at=notified)
        self.put("incidents", inc("a", "2026-08-04T10:00"), inc("b", "2026-08-04T10:01"), inc("c", ""), inc("d", "", 0))
        self.assertEqual(self.results("CYB-01"), {"a": "PASS", "b": "EXCEPTION", "c": "EXCEPTION"})

    def test_missing_and_empty_sections(self):
        security, theft = self.results("DOC-01"), self.results("DOC-02")
        self.assertEqual([k for k, v in security.items() if v != "PASS"], ["748.0(c)"])
        self.assertEqual([k for k, v in theft.items() if v != "PASS"], ["717.90(e)(4)"])

    def test_board_report(self):
        def report_on(topic, day):
            self.put("board_reports", dict(report_id="1", topic=topic, presented=day))
            return list(self.results("DOC-03").values())
        self.assertEqual(report_on("information_security", "2025-12-15"), ["PASS"])
        self.assertEqual(report_on("information_security", "2025-12-14"), ["EXCEPTION"])
        self.assertEqual(report_on("identity_theft", "2026-12-01"), ["EXCEPTION"])

    def test_no_data_is_not_a_pass(self):
        res = run(self.dir)
        self.assertEqual(res["CTR-01"]["status"], "NO_DATA")


class BadInput(Folder):
    def stops(self, text):
        with self.assertRaisesRegex(load.DataError, text):
            load.load(self.dir, CATALOG, AS_OF)

    def test_bad_rows_stop_the_run(self):
        good = dict(ctr_id="C1", member_id="A", business_date="2026-08-03", direction="in", filed_date="2026-08-10")
        for change, message in ((dict(filed_date=""), "blank"), (dict(filed_date="08/10/2026"), "filed_date"),
                                (dict(direction="IN"), "must be one of"), (dict(filed_date="2026-12-16"), "after the testing date")):
            with self.subTest(message):
                self.put("ctr", dict(good, **change))
                self.stops(message)
        self.put("ctr", good, good)
        self.stops("duplicate")

    def test_missing_file_and_column(self):
        (self.dir / "ctr.csv").write_text("ctr_id\nC1\n")
        self.stops("missing columns")
        (self.dir / "ctr.csv").unlink()
        self.stops("missing file")


class Mapping(unittest.TestCase):
    def trace(self, program, statuses="PASS"):
        return engine.trace(program, CATALOG, {t: {"status": statuses} for t in CATALOG["tests"]})

    def test_gaps(self):
        kinds = {(g[0], g[1]) for g in self.trace(generator.PROGRAM)["gaps"]}
        self.assertIn(("Risk with no control", "R7"), kinds)
        self.assertIn(("Control with no requirement", "C09"), kinds)
        self.assertIn(("Possible duplicate controls", "C01 + C02"), kinds)
        self.assertIn(("Requirement with no test", "CTR-KEEP"), kinds)

    def test_untested_requirement_is_never_a_pass(self):
        program = copy.deepcopy(generator.PROGRAM)
        program["controls"]["C01"]["requirements"].append("CTR-KEEP")
        traced = self.trace(program)
        self.assertEqual(traced["control_status"]["C01"], "NOT_TESTED")
        self.assertEqual(traced["control_status"]["C02"], "PASS")

    def test_unknown_id_stops(self):
        program = copy.deepcopy(generator.PROGRAM)
        program["controls"]["C01"]["requirements"] = ["TYPO"]
        with self.assertRaisesRegex(ValueError, "TYPO"):
            self.trace(program)

    def test_catalog_tests_all_have_sql_and_a_requirement(self):
        used = {t for r in CATALOG["requirements"].values() for t in r["tests"]}
        files = {p.stem for p in (engine.HERE / "sql").glob("*.sql")}
        self.assertEqual(set(CATALOG["tests"]), used)
        self.assertEqual(set(CATALOG["tests"]), files)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def test_finds_exactly_the_planted_exceptions(self):
        for seed in range(20):
            with self.subTest(seed=seed):
                generator.generate(self.dir, seed)
                expected = json.loads((self.dir / "expected.json").read_text())
                results = run(self.dir)
                for test_id, items in expected.items():
                    found = [r["item"] for r in results[test_id]["rows"] if r["result"] == "EXCEPTION"]
                    self.assertEqual(sorted(found), sorted(items), test_id)

    def test_cli_and_workpaper(self):
        data, out = str(self.dir / "d"), self.dir / "o"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["generate", "--out", data]), 0)
            run = ["run", data, "--as-of", AS_OF, "--out", str(out)]
            self.assertEqual(main(run), 0)
            self.assertEqual(main(run + ["--fail-on-exceptions"]), 2)
            self.assertEqual(main(["run", str(self.dir / "nope"), "--as-of", AS_OF, "--out", str(out)]), 1)
        book = load_workbook(out / "workpaper.xlsx")
        self.assertEqual(book.sheetnames, ["Summary", "Exceptions", "All items", "Traceability", "Mapping gaps", "Method"])
        total = sum(row[5] for row in book["Summary"].iter_rows(min_row=2, values_only=True))
        self.assertEqual(book["Exceptions"].max_row - 1, total)
        with (out / "exceptions.csv").open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), total)

    def test_formula_text_is_made_safe(self):
        self.assertEqual(report._safe("=HYPERLINK(1)"), "'=HYPERLINK(1)")
        self.assertEqual(report._safe("M1"), "M1")


if __name__ == "__main__":
    unittest.main()
