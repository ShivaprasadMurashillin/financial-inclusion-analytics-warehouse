# KPI definitions (INR)

**PAR30 / PAR90:** At a month-end, sum outstanding principal for loans with DPD ≥30 / ≥90 divided by total outstanding principal, ×100. Closed loans have zero balance and remain in the portfolio. Null if total outstanding is zero.

**Collection efficiency:** Monthly servicing collections divided by opening arrears plus current-month scheduled dues, ×100. Collections can settle older arrears. Null when demand is zero.

**Repayment vintage:** For each disbursement-month cohort and MOB, cumulative collections applied to due installments divided by cumulative scheduled dues, ×100. MOB 1 is the first scheduled installment period. Use only observable MOBs and retain the full cohort.

**Digital share by value / count:** Digital transaction value / all accepted transaction value ×100; digital accepted transaction count / all accepted transaction count ×100. Every non-cash channel is digital. Missing feed periods are incomplete.

**MoM growth:** (current-month digital value or count − previous-month value or count) / previous-month value or count ×100. **YoY growth:** same formula against the same month in the prior year. Null when comparison is zero or unavailable.

**Average payment size:** normalized INR accepted payment value for channel / accepted transaction count for channel. Payment channel feeds are not imputed.
