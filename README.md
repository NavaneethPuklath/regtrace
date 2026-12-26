# RegTrace

[![tests](https://github.com/NavaneethPuklath/regtrace/actions/workflows/tests.yml/badge.svg)](https://github.com/NavaneethPuklath/regtrace/actions/workflows/tests.yml)

RegTrace tests a credit union's security and fraud transactions, and its program documents, against federal regulations. It writes an Excel workpaper and shows where processes, risks, controls and regulations do not connect.

Python 3.10+, SQL (SQLite) and `openpyxl`.

> **All data here is synthetic.** The credit union, members and exceptions are made up. This is a learning project, not legal advice, and no compliance professional has reviewed it.

## What it tests

| Test | Rule | Regulation |
|---|---|---|
| CTR-01 | Cash over $10,000 in one business day has a currency transaction report, counting split transactions | 31 CFR 1010.311, 1010.313 |
| CTR-02 | Those reports are filed within 15 days | 31 CFR 1010.306(a)(1) |
| SAR-01 | Suspicious activity reports are filed within 30 days, or 60 if no suspect was known | 12 CFR 748.1(d)(2)(i) |
| EFT-01 | Transfer disputes are decided or credited within 10 business days, or 20 for new accounts | 12 CFR 1005.11(c) |
| EFT-02 | Longer investigations end within 45 days, or 90 for some transfers | 12 CFR 1005.11(c) |
| EFT-03 | Results are reported within 3 business days | 12 CFR 1005.11(c) |
| EFT-04 | Errors are corrected within 1 business day | 12 CFR 1005.11(c) |
| CYB-01 | NCUA hears about a reportable cyber incident within 72 hours | 12 CFR 748.1(c) |
| DOC-01 | The security program covers every required purpose | 12 CFR 748.0(b), (c) |
| DOC-02 | The identity theft program has every required element | 12 CFR 717.90(d)(2), (e) |
| DOC-03 | The board gets an information security report each year | 12 CFR 748, Appendix A (guideline) |

I read the rules on [eCFR](https://www.ecfr.gov) as of December 22, 2026. Check the current text before relying on a test. Each one is a short SQL file in [`regtrace/sql`](regtrace/sql), so a reviewer can read exactly what was checked.

## Quick start

```bash
git clone https://github.com/NavaneethPuklath/regtrace.git
cd regtrace
pip install -r requirements.txt

python3 -m regtrace run sample_data --as-of 2026-12-15 --out out
```

Open `out/workpaper.xlsx`. It has a summary, exceptions with blank columns for the analyst's conclusion, every item tested, traceability, mapping gaps and the method. The same results are saved as CSV for Power BI, plus a one-page `summary.md`.

`--fail-on-exceptions` exits with code 2, for scheduled jobs. `python3 -m regtrace generate --out data` makes new synthetic data.

## Results on the sample

It tested 1,609 items and found 31 exceptions, exactly the ones planted. The tests repeat this on 20 other random data sets. That shows the rules work as written on made-up data. It says nothing about accuracy on real records.

**Why test everything?** Auditors often test a sample. RegTrace also works out the chance that a random sample, sized for 95% confidence that fewer than 5% of items fail, would contain none of the exceptions. For the four transfer tests that chance is 40% to 49%. Rare failures are easy to miss in a sample, and SQL can check every item for the same effort.

## Mapping

`program.json` links each process, risk and control to a regulation and a NIST CSF 2.0 outcome. RegTrace then lists:

- regulations with no control or no test
- risks with no control
- controls that serve no regulation
- controls that may be duplicates, because they cover the same process, risks and regulations

A control with an untested regulation is `NOT_TESTED`, never `PASS`.

## Choices a reviewer should know

- **An exception is a lead, not a violation.** A person has to check it.
- **Business days** are Monday to Friday, except Federal Reserve holidays. Your offices may keep other days.
- **Deadlines** that fall on a weekend are not moved.
- **Document tests** check that a section exists and has at least 15 words. They cannot judge quality.
- **Not covered:** CTR exemptions, cash moved on behalf of another person, disputes where written confirmation was required but not received, accounts under Regulation T, and catastrophic act reports.
- **Bad input stops the run.** Blank dates, duplicate IDs, unknown codes and dates after the testing date raise an error. An empty table reports `NO_DATA`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

28 tests cover each deadline on its last allowed day and the day after, the sampling math, bad input, mapping and the workpaper. GitHub Actions runs them on Python 3.10, 3.12 and 3.13.

Built with [Claude Code](https://claude.com/claude-code).

## License

MIT
