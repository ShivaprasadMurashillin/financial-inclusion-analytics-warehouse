# Seeded issues and handling

| ID | Seeded issue | Detection | Treatment |
|---|---|---|---|
| D01 | Duplicate loan row | loan_id duplicate profiler/test | keep first stable source row |
| D02 | Duplicate payment transaction | transaction_id duplicate profiler/test | keep one source row |
| D03 | BR0101 payment feed absent, 2025-06 | branch-month completeness | flag incomplete; preserve variance, no invented payments |
| D04 | Subset amounts in paise | unit profiling | divide raw amount by 100 to INR |
| D05 | Orphan payment | loan anti-join | quarantine from accepted payment fact |
| D06 | Stale reported DPD in selected April 2025 snapshots | schedule-derived DPD comparison | curated DPD is recalculated; raw value retained |

Full-scale manifest counts from the reproducible 60,000-loan run: D01 1 row, D02 1 row, D03 1,713 removed payment rows, D04 8,829 PAISE rows remaining after feed removal, D05 1 orphan, and D06 10 stale snapshot rows. All six issue classes were detected; the latest 39-test suite passed. A separate warehouse date-format inconsistency was found by the MOB test and corrected in staging. `seed_manifest.json`, `outputs/seed_comparison.csv` and `docs/test_report.md` contain the run evidence.

Actual affected row counts and identifiers are generated in `seed_manifest.json`. The test suite detects the six seeded classes and checks curated invariants.
