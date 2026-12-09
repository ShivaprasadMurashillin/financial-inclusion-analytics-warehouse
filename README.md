# Financial Inclusion Analytics Warehouse



## 1. Project overview

This project builds a repeatable analytics warehouse for a fictional financial-inclusion lender. It turns invented loan, installment, servicing and transaction records into a tested SQLite star schema, portfolio KPIs and an interactive dashboard. It demonstrates data generation, profiling, cleaning, dimensional modelling, SQL transformations, data-quality testing and independent financial validation. Machine learning is outside Task 10's scope.

The completed full-scale run contains 60,000 loans, 935,814 contractual installments, 882,723 raw transaction rows after the deliberate feed removal, and 1,350,882 loan-month servicing snapshots. The final reporting date is 31 October 2026. No real borrower or external dataset is used.

## 2. Business context

Financial inclusion lenders need to know whether customers are repaying as contracted, where overdue balances are concentrated, how collections compare with demand, and whether borrowers can increasingly use digital channels. These measures help portfolio, branch and product teams identify risk, monitor collection performance and understand operational changes. A reliable warehouse is important because the same payment can affect portfolio risk, servicing totals and channel trends in different ways.

This project keeps those measures traceable to their sources. Loan-month servicing snapshots support portfolio and collection analysis; transaction-level events preserve payment dates, channels, counts and values. A missing transaction feed is reported as incomplete so an absent channel record is not mistaken for confirmed zero collections.

## 3. Task requirements addressed

The implementation generates more than 50,000 invented loans across multiple states and branches, records more than two years of payment activity, and creates repayment variation by product, branch and borrower segment. It seeds and documents six source issues, profiles the raw files before modelling, builds a star schema and repeatable SQL transformations, runs more than 20 automated data-quality checks, calculates the required financial and digital KPIs, builds four dashboard views and independently checks PAR30 from raw data.

The final full-scale test run completed with **39 passed and 0 failed**. A newly added MOB check caught source loan dates stored as `DD-MM-YYYY` while reporting and installment dates were ISO; staging now normalises both loan dates to ISO before modelling. KPI values from independent Pandas calculations match the warehouse values. See the run evidence in `outputs/` and the detailed reports linked below.

## 4. Technology stack

- **Python 3.10+** for deterministic generation, loading, profiling and validation.
- **NumPy and Pandas** for synthetic behaviours and independent raw-data calculations.
- **SQLite** as the local analytical database, as permitted by the project specification.
- **SQL** for typed staging, dimensions, facts, quality tables and KPI views.
- **pytest** for the automated quality suite.
- **Streamlit** for the interactive dashboard, using its native charts and controls.
- **Markdown and Mermaid** for the schema and technical documentation.

No cloud account or paid service is required.

## 5. Architecture

```text
Fixed-seed generator
        |
        v
Raw CSV sources  --->  Manifest-blind profiling  --->  Seed comparison
        |
        v
SQLite raw tables  --->  Staging and reference tables  --->  Star-schema facts/dimensions
                                                              |
                                                              v
                                     QA, completeness and KPI views
                                                              |
                                                              v
                                        Streamlit dashboard + validation reports
```

`src/run_pipeline.py` loads raw CSVs, runs raw profiling, loads the independently identified DPD corrections, and executes the numbered SQL transformation file. It rebuilds the derived SQLite database from the CSV sources, so reruns do not append duplicate warehouse rows.

## 6. Dataset description

The fixed random seed is **42**. The generated portfolio contains 60,000 unique synthetic loans, five states, 20 fictional branches, four loan products, five borrower segments and four channels. Disbursement dates span 2024 through 2025; schedules and servicing snapshots continue through October 2026. The transaction feed spans February 2024 through October 2026 (33 reporting months).

The files in `data/raw/` are:

- `loans.csv`: one row per loan, with branch, state, product, segment, principal, annual rate, tenure and repayment profile.
- `loan_installments.csv`: one row per contractual installment, with due date, total due, interest and principal components.
- `payments.csv`: one row per source payment transaction, with transaction ID, designated installment, date, amount, unit, channel and status.
- `loan_monthly.csv`: one row per loan per reporting month-end, with dues, collections, arrears, principal outstanding, DPD and status.

The raw transaction file includes the planted duplicate, orphan, mixed-unit rows and removed branch-month feed. It is preserved as source evidence; cleaning occurs in staging.

## 7. Data generation and repayment behaviour

The generator creates amortizing installment schedules with rounded INR amounts. Payment behaviour varies with product, branch and segment. It models regular and late payments, partial settlements, temporary misses that are usually cured, and a persistent-default group. Product-level persistent-default probabilities use a 2.5%–5.5% base adjusted by branch performance and rural segment. The generator records the actual resulting status distribution rather than assuming a desired KPI.

Channels include UPI, cash, bank transfer and auto-debit. Cash is classified as non-digital; every other channel is digital. Digital adoption probabilities rise over time, while the dashboard calculates the actual value and count shares from transactions. The target probabilities are not substituted for measured dashboard results.

Each generated transaction carries an `installment_id` designating the contract installment it is intended to settle. Partial payments accumulate against that installment and it remains unpaid for DPD purposes until its due amount is covered. Payments are not redistributed across older installments using FIFO; this designated-installment policy is consistent with the generated data model.

## 8. Profiling, seeded issues and cleaning

`src/profile_raw.py` examines raw row counts, missingness, units, duplicates, orphan references, branch-month coverage and DPD discrepancies without using the seed manifest to discover issues. `src/compare_seeded_issues.py` compares findings with the manifest only after profiling.

The six seeded issues and treatments are:

1. Duplicate loan row: retain the canonical loan ID row.
2. Duplicate payment transaction: retain one transaction ID.
3. Missing BR0101 feed in June 2025: retain an incomplete-period flag and do not fabricate channel transactions.
4. Paise amounts: convert the explicitly identified unit to INR by dividing by 100.
5. Orphan transaction: quarantine it from the accepted fact.
6. Ten stale reported DPD values in April 2025: independently compare the installment schedule and accepted transactions, then load corrected DPD values for those rows.

All six issue classes were detected in the full-scale run. The missing feed removed 1,713 source payment rows; the final raw file contains 8,829 PAISE rows after feed removal. `qa_branch_month_completeness` preserves the missing period and its servicing-versus-transaction variance.

## 9. Database design and grain

The database separates `raw_*` source tables, `stg_*` cleaned tables/views, reference and dimension tables, `mart` facts/KPI views, and QA/quarantine evidence. `dim_date`, `dim_state`, `dim_branch`, `dim_loan_product`, `dim_borrower_segment`, `dim_payment_channel` and `dim_loan` provide descriptive context.

The two main facts use different grains because they answer different questions:

- **`fact_repayment_month`: one row per loan per reporting month-end.** This periodic snapshot supports month-end outstanding principal, DPD, PAR, collection demand and cohort progress.
- **`fact_payment`: one row per accepted, unique successful transaction.** This event grain preserves payment date, amount, channel and designated `installment_id` for digital shares, growth, channel averages, transaction counts and installment-level traceability.

The schedule is a supporting contract table at one row per installment per loan. The Mermaid schema source is `docs/schema_diagram.mmd`; column units and transformation sources are recorded in `docs/data_dictionary.md`.

## 10. Data-quality testing

The 39 pytest checks cover raw anomaly detection, staging cleanup, unique grains, dimension references, schedule dates and principal reconciliation, installment-designation invariants, positive and normalized payments, DPD and status rules, outstanding-principal bounds, branch-month reconciliation, PAR ordering, vintage MOB and KPI ranges. They include a check that the MOB stored on every loan-month fact matches its normalized first due date. The designated-installment checks require a valid installment for the same loan, prohibit payment before its due date, and cap cumulative assigned payments within a one-cent rounding tolerance.

The final results are included in `outputs/test_results.csv`, `outputs/test_results.json` and `outputs/test_results.xml`. `docs/test_report.md` summarizes the run and issue coverage.

## 11. KPI methodology and full-run results

All amounts are INR. The full-run dashboard date is **2026-10-31**.

- **PAR30 (%)** = outstanding principal for loans with DPD ≥ 30 ÷ total outstanding principal × 100 = **38.840528%**.
- **PAR90 (%)** = outstanding principal for loans with DPD ≥ 90 ÷ total outstanding principal × 100 = **18.169939%**.
- **Collection efficiency (%)** = current-period servicing collections ÷ (opening arrears + current scheduled dues) × 100 = **38.746414%** for October 2026.
- **Vintage (%)** for a disbursement cohort and months-on-book (MOB) = cumulative collections applied to due installments ÷ cumulative scheduled dues × 100. MOB 1 is the first scheduled due month. January 2024 MOB 1 is **57.340169%**.
- **Digital share by value (%)** = non-cash accepted payment value ÷ all accepted payment value × 100.
- **Digital share by count (%)** = non-cash accepted payment count ÷ all accepted payment count × 100.
- **MoM/YoY growth (%)** = (current digital value or count − comparison-period digital value or count) ÷ comparison-period digital value or count × 100. Zero or unavailable comparison bases are undefined.
- **Average payment size by channel (INR)** = normalized accepted amount ÷ accepted transaction count for the channel.

PAR is balance-weighted; it is not the percentage of borrowers overdue. At the final snapshot, 7,313 of 60,000 loans are 30+ DPD (12.19% of all loans), while 3,114 are 90+ DPD and 40,268 are closed with zero outstanding balances. PAR30's denominator is outstanding principal, not loan count or original disbursement. The one-page formulas are in `docs/kpi_definitions.md`; raw-to-warehouse comparisons for every required KPI are in `docs/kpi_validation.md`.

Digital share rose from 36.71% to 74.88% by value and from 37.37% to 74.50% by count between February 2024 and October 2026. Average payment sizes and growth comparisons were independently recalculated from raw transactions.

## 12. Dashboard

Launch `dashboard/app.py` after building the database. It queries the SQLite warehouse and provides four views:

1. **Portfolio health:** outstanding principal, PAR30/PAR90, risk-balance trends and downloadable filtered KPIs.
2. **Collection efficiency:** weighted state and branch comparisons, collections versus demand and filtered downloads.
3. **Repayment vintage:** cohort curves by MOB, with closed and defaulted loans retained in the cohort.
4. **Digital collections:** digital shares by value/count, MoM and YoY growth, payment volumes and channel averages.

State, branch, product and reporting-date controls filter the views. The digital page displays the incomplete BR0101 / June 2025 feed warning. UI render and filter checks are recorded in `docs/dashboard_validation.md`. The `screenshots/` folder contains seven genuine browser captures of the running dashboard, including all four views, the missing-feed warning and an example with filters applied, for offline review.

## 13. Independent validation

`src/hand_check.py` uses Pandas and `data/raw/loan_monthly.csv`, independently selects the October 2026 snapshot, sums total outstanding principal and the 30+ DPD balance, then divides the sums. It does not use the warehouse KPI to calculate the answer. Raw result: INR 204,947,560.76 ÷ INR 527,664,195.84 × 100 = **38.840528%**. The warehouse result is **38.840528%**, with a 0.000000 percentage-point difference. `src/validate_kpis.py` independently recalculates PAR30, PAR90, collection efficiency, a vintage cell, digital monthly shares/growth and channel averages.

## 14. Reproduce the project

Run from the project root with Python 3.10 or later:

```powershell
python -m pip install -r requirements.txt
python src/generate_data.py
python src/profile_raw.py
python src/run_pipeline.py
pytest -q --junitxml=outputs/test_results.xml
python src/export_test_results.py
python src/hand_check.py
python src/validate_kpis.py
streamlit run dashboard/app.py
```

The generator defaults to 60,000 loans and writes the fixed-seed CSV sources to `data/raw/`. For a quick development smoke run only, set `DVARA_N_LOANS` to a smaller value before generation. The final database is `outputs/warehouse_full.sqlite`; the pipeline recreates it from raw sources in a sidecar file and atomically publishes it after a successful run, avoiding a partially written database for an open dashboard.

## 15. Project structure

```text
data/raw/     generated CSV sources (created by generator)
src/          generator, profiler, pipeline, validation and report scripts
sql/          repeatable SQLite transformations and KPI views
tests/        pytest data-quality suite
dashboard/    Streamlit application
docs/         schema, KPI, quality, profiling, hand-check and project reports
screenshots/  genuine dashboard captures for offline review
outputs/      generated database and run evidence
```

## 16. Assumptions and limits

All values and identifiers are synthetic. The branch-month channel feed is intentionally incomplete and is not reconstructed from monthly servicing totals. Designated-installment application is used; the source does not implement FIFO redistribution across installments. The repayment profile probabilities are scenario assumptions, not estimates about real borrowers. SQLite, the CSV files and the database are excluded from the submission ZIP to keep it small; run the commands above to regenerate them. Source code, test reports, KPI validation, schema, write-up and dashboard screenshots are included in the ZIP.

## 17. Additional documentation

- [Schema diagram (PNG)](docs/schema_diagram.png)
- [Schema diagram source](docs/schema_diagram.mmd)
- [Data dictionary](docs/data_dictionary.md)
- [Seeded issue register](docs/seeded_issues.md)
- [Raw profiling report](docs/data_profiling_report.md)
- [KPI definitions](docs/kpi_definitions.md)
- [Test report](docs/test_report.md)
- [Independent KPI validation](docs/kpi_validation.md)
- [PAR30 hand check](docs/hand_check.md)
- [Dashboard validation](docs/dashboard_validation.md)
- [Project summary](docs/project_summary.md)
- [Project summary (DOCX)](Project_Summary.docx)
- [Portfolio health image](screenshots/01_portfolio_health.png)
- [Collection efficiency by state](screenshots/02_collection_efficiency_state.png)
- [Collection efficiency by branch](screenshots/03_collection_efficiency_branch.png)
- [Repayment vintage image](screenshots/04_repayment_vintage.png)
- [Digital collections image](screenshots/05_digital_collections.png)
- [Missing feed warning](screenshots/06_missing_feed_warning.png)
- [Dashboard filter example](screenshots/07_filter_example.png)
