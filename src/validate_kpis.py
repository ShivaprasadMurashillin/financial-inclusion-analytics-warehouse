"""Independent Pandas recalculation of every required KPI from raw CSVs."""
from pathlib import Path
import sqlite3
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]; RAW=ROOT/'data/raw'; DB=ROOT/'outputs/warehouse_full.sqlite'; DATE='2026-10-31'
def main():
    loans=pd.read_csv(RAW/'loans.csv').drop_duplicates('loan_id')
    # Source extracts may use DD-MM-YYYY or ISO; normalise before cohort/MOB math.
    for col in ['disbursement_date','first_due_date']:
        loans[col]=pd.to_datetime(loans[col],format='mixed',dayfirst=True).dt.strftime('%Y-%m-%d')
    loan_ids=set(loans.loan_id)
    monthly=pd.read_csv(RAW/'loan_monthly.csv')
    snap=monthly[monthly.reporting_date==DATE].drop_duplicates('loan_id')
    total=float(snap.principal_outstanding.sum())
    par30bal=float(snap.loc[snap.dpd>=30,'principal_outstanding'].sum()); par90bal=float(snap.loc[snap.dpd>=90,'principal_outstanding'].sum())
    hand30=100*par30bal/total; hand90=100*par90bal/total
    # Whole-portfolio, additive collection efficiency for the final reporting month.
    serv=monthly[monthly.reporting_date==DATE]
    collection=float(serv.amount_paid_month.sum()); demand=float((serv.opening_arrears+serv.amount_due_month).sum())
    efficiency=100*collection/demand if demand else None
    # One vintage cell: January 2024 disbursements, MOB 1 = first due month.
    cohort_loans=loans[loans.disbursement_date.str[:7]=='2024-01'][['loan_id','first_due_date']]
    cohort_month=cohort_loans.first_due_date.iloc[0][:7] if len(cohort_loans) else None
    mob1=pd.Period(cohort_month,'M') if cohort_month else None
    cohort=snap # only for type stability; full month history below is needed for the cohort calculation
    allm=monthly.merge(loans[['loan_id','disbursement_date','first_due_date']],on='loan_id',how='inner')
    allm['cohort_month']=allm.disbursement_date.str[:7]
    allm['mob']=(pd.PeriodIndex(allm.reporting_date,freq='M').asi8-pd.PeriodIndex(allm.first_due_date,freq='M').asi8)+1
    allm['mob']=allm.mob.astype(int)
    vintage_raw=allm[(allm.cohort_month=='2024-01')&(allm.mob==1)]
    vintage_due=float(vintage_raw.amount_due_cum.sum()); vintage_collected=float(vintage_raw.amount_paid_cum.sum())
    vintage_pct=100*vintage_collected/vintage_due if vintage_due else None
    # Clean transaction source independently: canonical ID, successful, valid loan, INR-normalized.
    tx=pd.read_csv(RAW/'payments.csv').drop_duplicates('transaction_id')
    tx=tx[(tx.transaction_status=='SUCCESS')&tx.loan_id.isin(loan_ids)].copy()
    tx['amount_inr']=tx.amount_raw.where(tx.amount_unit=='INR',tx.amount_raw/100)
    tx['month']=tx.payment_date.str[:7]; tx['is_digital']=tx.payment_channel.ne('Cash')
    tm=tx.groupby('month').agg(digital_value=('amount_inr',lambda s:s[tx.loc[s.index,'is_digital']].sum()),total_value=('amount_inr','sum'),
        digital_count=('is_digital','sum'),total_count=('transaction_id','count')).sort_index()
    tm['digital_share_value']=100*tm.digital_value/tm.total_value
    tm['digital_share_count']=100*tm.digital_count/tm.total_count
    tm['mom_value_growth']=100*tm.digital_value.pct_change(); tm['mom_count_growth']=100*tm.digital_count.pct_change()
    tm['yoy_value_growth']=100*(tm.digital_value-tm.digital_value.shift(12))/tm.digital_value.shift(12)
    tm['yoy_count_growth']=100*(tm.digital_count-tm.digital_count.shift(12))/tm.digital_count.shift(12)
    channel=tx.groupby('payment_channel').amount_inr.mean().to_dict()
    con=sqlite3.connect(DB)
    w=con.execute("select par30,par90 from kpi_portfolio_health where reporting_date=?",(DATE,)).fetchone()
    ce=con.execute("select 100.0*sum(collections)/sum(demand) from kpi_collection_efficiency where reporting_date=?",(DATE,)).fetchone()[0]
    wv=con.execute("select vintage_pct from kpi_vintage where cohort_month='2024-01' and mob=1").fetchone()[0]
    wd=con.execute("select month,digital_share_value,digital_share_count,mom_value_growth,mom_count_growth,yoy_value_growth,yoy_count_growth from kpi_digital_monthly order by month").fetchall()
    wa={r[0]:r[1:] for r in wd}; wch=dict(con.execute('select payment_channel,avg_payment_inr from kpi_channel_average').fetchall()); con.close()
    digital_cols=['digital_share_value','digital_share_count','mom_value_growth','mom_count_growth','yoy_value_growth','yoy_count_growth']
    digital_diffs={k:max(abs(float(a)-float(b)) for a,b in zip(tm.loc[k,digital_cols],wa[k]) if pd.notna(a) and b is not None) for k in tm.index if k in wa}
    report=[('# Independent raw-to-warehouse KPI validation',''),('Reporting snapshot',DATE),
      ('PAR30',f'raw {hand30:.6f}% | warehouse {w[0]:.6f}% | Δ {abs(hand30-w[0]):.9f} pp'),
      ('PAR90',f'raw {hand90:.6f}% | warehouse {w[1]:.6f}% | Δ {abs(hand90-w[1]):.9f} pp'),
      ('Collection efficiency',f'raw {efficiency:.6f}% ({collection:,.2f} / {demand:,.2f}) | warehouse {ce:.6f}% | Δ {abs(efficiency-ce):.9f} pp'),
      ('Vintage January 2024, MOB 1',f'raw {vintage_pct:.6f}% ({vintage_collected:,.2f} / {vintage_due:,.2f}) | warehouse {wv:.6f}% | Δ {abs(vintage_pct-wv):.9f} pp'),
      ('Digital monthly series',f'{len(tm)} months; maximum absolute difference across shares and MoM/YoY growth = {max(digital_diffs.values()):.9f}'),
      ('Digital share endpoints',f"{tm.iloc[0].digital_share_value:.2f}% value / {tm.iloc[0].digital_share_count:.2f}% count at {tm.index[0]} → {tm.iloc[-1].digital_share_value:.2f}% / {tm.iloc[-1].digital_share_count:.2f}% at {tm.index[-1]}"),
      ('Average payment size by channel',', '.join(f'{k}: INR {v:,.2f} (warehouse INR {wch[k]:,.2f})' for k,v in sorted(channel.items())))]
    out='\n'.join(f'| {a} | {b} |' for a,b in report)
    (ROOT/'docs/kpi_validation.md').write_text('# Independent KPI validation\n\n| Measure | Raw recalculation and warehouse comparison |\n|---|---|\n'+out+'\n\nRaw calculations use Pandas and public source CSVs; the warehouse is queried only after independent values are calculated. Amount units are normalized using the raw unit field. Duplicate transactions and invalid loan references are excluded from channel calculations.\n',encoding='utf-8')
    print('\n'.join(f'{a}: {b}'.replace('Δ','difference').replace('→','to') for a,b in report[1:]))
if __name__=='__main__': main()
