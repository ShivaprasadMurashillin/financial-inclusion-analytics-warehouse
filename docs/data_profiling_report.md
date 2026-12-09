# Raw data profiling and PAR30 investigation

The public raw files contain 60,001 loan rows (one planted duplicate), 935,814 installment rows, 882,723 payment rows and 1,350,882 loan-month snapshots. After canonical duplicate removal and orphan quarantine, `fact_payment` contains 882,721 accepted transactions. Transaction dates span 2024-02-29 to 2026-10-31, covering 33 months. No external data or real borrower identifiers are used.

## Seeded findings

The manifest-blind profiler reports one duplicate loan ID, one duplicate transaction ID, 8,829 amounts in paise, one orphan loan reference, the missing BR0101/2025-06 transaction feed, and 10 stale April 2025 DPD values. DPD profiling independently joins the contractual schedule to successful normalized payments and compares the oldest unpaid due date with the servicing report. The feed-gap check compares observed transactions with nonzero core servicing collections. The seed comparison is `outputs/seed_comparison.csv`.

## PAR30 result and population context

At 2026-10-31, 52,687 loans have DPD 0, 2,959 are 30–59 DPD, 1,240 are 60–89, 442 are 90–179 and 2,672 are 180+ DPD. Status counts are 40,268 closed, 12,419 current, 4,199 delinquent and 3,114 defaulted. There are 7,313 loans at 30+ DPD and 3,114 at 90+ DPD. The total outstanding principal is INR 527,664,195.84; 30+ DPD outstanding principal is INR 204,947,560.76; 90+ DPD outstanding principal is INR 95,876,264.55. Thus PAR30 is 38.840528% and PAR90 is 18.169939%.

PAR30 is balance-weighted: 7,313/60,000 = 12.19% of all loans are 30+ DPD, while closed loans have zero balances. Among the 19,732 non-closed loans, 37.06% are 30+ DPD. The generator assigns product-specific persistent-default probabilities of 2.5%–5.5%, adjusted by branch performance and rural segment, and models missed installments with 98% cure probability for loans outside the persistent-default cohort. The synthetic scenario therefore has elevated risk, but it does not imply that 99.6% of borrowers defaulted. The denominator is total outstanding principal, not loan count or original disbursement.

The raw feed contains 8,829 PAISE rows; unit conversion is explicit from `amount_raw` and `amount_unit`, and all curated payment measures are INR. Complete branch-month servicing collections reconcile to accepted transactions within rounding tolerance. The deliberately missing feed is preserved as incomplete. Profiling outputs are `outputs/profiling_summary.csv` and `outputs/profiling_findings.csv`.
