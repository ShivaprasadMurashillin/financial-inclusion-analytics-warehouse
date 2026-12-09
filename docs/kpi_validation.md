# Independent KPI validation

| Measure | Raw recalculation and warehouse comparison |
|---|---|
| # Independent raw-to-warehouse KPI validation |  |
| Reporting snapshot | 2026-10-31 |
| PAR30 | raw 38.840528% | warehouse 38.840528% | Δ 0.000000000 pp |
| PAR90 | raw 18.169939% | warehouse 18.169939% | Δ 0.000000000 pp |
| Collection efficiency | raw 38.746414% (95,280,037.24 / 245,906,724.13) | warehouse 38.746414% | Δ 0.000000000 pp |
| Vintage January 2024, MOB 1 | raw 57.340169% (10,327,006.07 / 18,010,072.60) | warehouse 57.340169% | Δ 0.000000000 pp |
| Digital monthly series | 33 months; maximum absolute difference across shares and MoM/YoY growth = 0.000000000 |
| Digital share endpoints | 36.71% value / 37.37% count at 2024-02 → 74.88% / 74.50% at 2026-10 |
| Average payment size by channel | Auto-Debit: INR 5,795.90 (warehouse INR 5,795.90), Bank Transfer: INR 5,815.79 (warehouse INR 5,815.79), Cash: INR 5,974.64 (warehouse INR 5,974.64), UPI: INR 5,811.64 (warehouse INR 5,811.64) |

Raw calculations use Pandas and public source CSVs; the warehouse is queried only after independent values are calculated. Amount units are normalized using the raw unit field. Duplicate transactions and invalid loan references are excluded from channel calculations.
