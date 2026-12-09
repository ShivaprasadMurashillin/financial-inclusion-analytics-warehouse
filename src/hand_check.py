"""Independent Pandas PAR30 calculation from raw monthly source."""
from pathlib import Path
import pandas as pd, sqlite3
ROOT=Path(__file__).resolve().parents[1]; DATE='2026-10-31'
def main():
    d=pd.read_csv(ROOT/'data/raw/loan_monthly.csv'); d=d[d.reporting_date==DATE].drop_duplicates('loan_id')
    total=d.principal_outstanding.sum(); risk=d.loc[d.dpd>=30,'principal_outstanding'].sum(); hand=100*risk/total
    c=sqlite3.connect(ROOT/'outputs/warehouse_full.sqlite'); warehouse=c.execute('select par30 from kpi_portfolio_health where reporting_date=?',(DATE,)).fetchone()[0]; c.close()
    print(f'loans={len(d)} total={total:.2f} 30+={risk:.2f} hand_PAR30={hand:.6f}% warehouse_PAR30={warehouse:.6f}% diff={abs(hand-warehouse):.6f}pp')
    (ROOT/'docs/hand_check.md').write_text(f'# Independent PAR30 hand check\n\nDate: {DATE}. Raw source: `data/raw/loan_monthly.csv` (Pandas, duplicate loan IDs deduplicated). Portfolio loans: {len(d):,}. Total outstanding principal: INR {total:,.2f}. 30+ DPD outstanding principal: INR {risk:,.2f}.\n\nFormula: INR {risk:,.2f} / INR {total:,.2f} × 100 = **{hand:.6f}%**. Warehouse result: **{warehouse:.6f}%**. Absolute difference: **{abs(hand-warehouse):.6f} percentage points**.\n')
if __name__=='__main__': main()
