# Financial Inclusion Analytics Warehouse Project Summary

**Project summary | Shivaprasad Murashillin**

## Data issues and quality results

The fixed-seed generator produced 60,000 loans across five states and 20 branches, 935,814 contractual instalments, 882,723 raw payment records and 1,350,882 loan-month snapshots. Profiling and automated tests detected **all six seeded issue classes; none were missed**: a duplicate loan, duplicate payment, the BR0101 June 2025 missing feed (1,713 affected records), 8,829 paise-denominated payment rows, one orphan transaction and ten stale DPD snapshots. The pipeline retains one canonical copy of duplicates, converts paise to INR, quarantines the orphan, recalculates DPD and flags the missing feed without fabricating transactions.

All 39 automated tests passed in the final full-scale run. An initial months-on-book (MOB) test failure exposed a real source-format inconsistency: loan dates used DD-MM-YYYY while instalment dates were ISO. Staging now normalises source dates before modelling, and the full-scale rerun passes.

## Schema grain and allocation

`fact_repayment_month` has one row per loan per month-end, supporting portfolio-risk balances and servicing-period performance. `fact_payment` has one row per accepted unique transaction, preserving its date, amount and channel for digital collections analysis. The two grains support complementary snapshot and event questions. Each generated payment designates its contractual `installment_id`; partial amounts accumulate against that instalment. Tests validate loan ownership, due-date ordering and assigned totals within one cent of rounding tolerance. Cross-instalment FIFO redistribution is not applied.

## Independent KPI hand check

At 31 October 2026, PAR30 was **38.840528%** and PAR90 was **18.169939%**, both weighted by outstanding principal. Independently using Pandas on the raw monthly servicing records:

**PAR30 = (30+ DPD outstanding principal / total outstanding principal) × 100**

**= (INR 204,947,560.76 / INR 527,664,195.84) × 100 = 38.840528%.**

The warehouse difference was **0.000000 percentage points**. There were 7,313 loans at 30+ DPD (12.19% of all loans); this is a balance-weighted portfolio-risk ratio, not the percentage of delinquent borrowers.
