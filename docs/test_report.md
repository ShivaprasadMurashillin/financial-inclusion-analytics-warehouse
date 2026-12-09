# Full-scale test report

**Run:** 60,000 generated loans; 935,814 contractual installment rows; 882,723 source payment rows before canonical duplicate/orphan exclusion; 1,350,882 monthly servicing snapshots. Latest run: `pytest -q --junitxml=outputs/test_results.xml` completed with **39 passed, 0 failed**.

The 39 checks cover raw duplicate/unit/orphan/feed/DPD anomalies, staging cleanup, all dimension joins including payment channel, fact grains, contract schedule and principal reconciliation, designated-installment reference/date/amount bounds (with one-cent rounding tolerance), positive and normalized payments, installment counts, balance bounds and closure status, DPD/default status, PAR ordering, branch-month reconciliation, vintage MOB and KPI ranges. `test_month_on_book_matches_first_due_date` initially failed on the full dataset and revealed that raw loan dates used DD-MM-YYYY while schedule/report dates used ISO. Staging now normalises both loan dates before creating dimensions and facts; the rerun passes.

The profiler independently detected all six seeded issue classes. D03 contains 1,713 removed payment rows for BR0101 in 2025-06; the completeness table preserves the gap and does not synthesize payments. D04 contains 8,829 paise rows after the missing-month removal. D06 contains 10 April 2025 DPD discrepancies; independent schedule/payment profiling identifies corrected values, which are loaded as QA evidence before transformations.

The earlier 200-loan smoke result (26 passed) has been superseded by this full-scale run. The final 60,000-loan warehouse is `outputs/warehouse_full.sqlite`.

The separate dashboard smoke check rendered all four tabs with no Streamlit exceptions, exercised state/branch/product filter changes, and observed the missing-feed warning; see `docs/dashboard_validation.md`.
