# Data dictionary (core marts)

| Table | Grain | Main fields | Unit / source |
|---|---|---|---|
| `dim_loan` | One row per canonical loan | loan_id, borrower_id, disbursement_date, principal_amount, tenure_months, repayment_profile | Principal in INR; raw loan master |
| `dim_state` | One row per state | state_name | Raw loan master |
| `dim_branch` | One row per branch | branch_code, branch_name, state_name | Raw loan master |
| `dim_loan_product` | One row per product | loan_product | Raw loan master |
| `dim_borrower_segment` | One row per segment | borrower_segment | Raw loan master |
| `dim_payment_channel` | One row per standard payment channel | payment_channel, is_digital | Channel mapping; non-cash is digital |
| `dim_date` | One row per calendar date in snapshot span | calendar_date, year, month, day, year_month, is_month_end | Calendar-derived |
| `fact_repayment_month` | One row per loan per reporting month-end | amount_due_month_inr, amount_paid_month_inr, opening_arrears, principal_outstanding_inr, dpd, status | INR; core servicing and schedule-derived DPD |
| `fact_payment` | One row per unique accepted successful transaction | transaction_id, loan_id, installment_id, payment_date, amount_inr, payment_channel, is_digital | INR after PAISE conversion; accepted transaction extract. `installment_id` preserves the generated designated-installment allocation. |

Raw source tables are loaded as `raw_*`; staging views apply explicit deduplication, unit conversion and orphan exclusion. QA tables preserve quarantined payments and branch-month completeness.
