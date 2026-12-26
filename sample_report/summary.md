# Regulatory testing summary, 2026-12-15

10 of 11 tests have exceptions. 1,609 items were tested and 31 need review.

| Test | Regulation | Tested | Exceptions | Chance a sample finds none |
|---|---|---|---|---|
| CTR-01 Cash over $10,000 has a CTR | 31 CFR 1010.311, 1010.313 | 90 | 4 | 9% |
| CTR-02 CTRs filed within 15 days | 31 CFR 1010.306(a)(1) | 86 | 3 | 17% |
| SAR-01 SARs filed within 30 or 60 days | 12 CFR 748.1(d)(2)(i) | 110 | 3 | 22% |
| EFT-01 Claims decided or credited in the first period | 12 CFR 1005.11(c)(1), (c)(2)(i), (c)(3)(i) | 420 | 5 | 49% |
| EFT-02 Extended investigations finished on time | 12 CFR 1005.11(c)(2), (c)(3)(ii) | 213 | 3 | 45% |
| EFT-03 Results reported within 3 business days | 12 CFR 1005.11(c)(1), (c)(2)(iv) | 416 | 6 | 43% |
| EFT-04 Errors corrected within 1 business day | 12 CFR 1005.11(c)(1), (c)(2)(iii) | 253 | 4 | 40% |
| CYB-01 Cyber incidents reported to NCUA within 72 hours | 12 CFR 748.1(c) | 6 | 1 | 0% |
| DOC-01 Security program has every required element | 12 CFR 748.0(b), (c) | 6 | 1 | 0% |
| DOC-02 Identity theft program has every required element | 12 CFR 717.90(d)(2), (e) | 8 | 1 | 0% |
| DOC-03 Annual information security report to the board | 12 CFR 748, Appendix A, III.F (guideline) | 1 | 0 | n/a |

## Mapping gaps

- **Requirement with no control:** CTR-KEEP, Keep each CTR for five years
- **Requirement with no control:** CATASTROPHE, Notify the regional director of a catastrophic act within 5 business days
- **Requirement with no test:** CTR-KEEP, Keep each CTR for five years
- **Requirement with no test:** CATASTROPHE, Notify the regional director of a catastrophic act within 5 business days
- **Risk with no control:** R7, Branch staff are harmed in a robbery
- **Control with no requirement:** C09, Monthly policy formatting check
- **Possible duplicate controls:** C01 + C02, Daily cash aggregation report / Branch manager review of large cash

Exceptions are leads for a person to check. Details are in `workpaper.xlsx`.
