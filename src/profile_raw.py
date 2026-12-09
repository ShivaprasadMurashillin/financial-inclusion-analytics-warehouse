"""Manifest-blind profiling of generated public source files."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'outputs'; RAW=ROOT/'data/raw'
def main():
    OUT.mkdir(exist_ok=True); findings=[]; summaries=[]
    for name in ['loans','loan_installments','payments','loan_monthly']:
        d=pd.read_csv(RAW/f'{name}.csv')
        summaries.append({'file':name,'rows':len(d),'columns':len(d.columns),'missing_cells':int(d.isna().sum().sum())})
        if name=='loans': findings += [{'issue':'duplicate loan_id','count':int(d.loan_id.duplicated().sum())}]
        if name=='payments':
            findings += [{'issue':'duplicate transaction_id','count':int(d.transaction_id.duplicated().sum())},{'issue':'non-INR unit values','count':int((d.amount_unit!='INR').sum())},{'issue':'orphan loan references','count':int((~d.loan_id.isin(pd.read_csv(RAW/'loans.csv').loan_id)).sum())}]
            d['month']=pd.to_datetime(d.payment_date).dt.strftime('%Y-%m'); branch_map=pd.read_csv(RAW/'loans.csv')[['loan_id','branch_code']].drop_duplicates('loan_id'); d=d.merge(branch_map,on='loan_id',how='left'); expected=pd.read_csv(RAW/'loan_monthly.csv'); expected=expected[(expected.branch_code=='BR0101')&(expected.reporting_date.str.startswith('2025-06'))]; observed=d[(d.branch_code=='BR0101')&(d.month=='2025-06')]; findings.append({'issue':'empty branch-month feed BR0101 2025-06','count':int(len(expected)>0 and len(observed)==0)})
        if name=='loan_monthly': findings += [{'issue':'negative amounts','count':int((d[['amount_due_month','amount_paid_month','principal_outstanding']]<0).any(axis=1).sum())},{'issue':'negative reported DPD','count':int((d.dpd<0).sum())}]
    # Independently derive April DPD from the schedule and successful transaction extract.
    asof='2025-04-30'
    sched=pd.read_csv(RAW/'loan_installments.csv',usecols=['installment_id','loan_id','due_date','installment_due_amount'])
    pay=pd.read_csv(RAW/'payments.csv',usecols=['transaction_id','installment_id','payment_date','amount_raw','amount_unit','transaction_status'])
    pay=pay.drop_duplicates('transaction_id'); pay=pay[(pay.transaction_status=='SUCCESS')&(pay.payment_date<=asof)].copy()
    pay['amount_inr']=pay.amount_raw.where(pay.amount_unit=='INR',pay.amount_raw/100)
    paid=pay.groupby('installment_id',as_index=False).amount_inr.sum()
    due=sched[sched.due_date<=asof].merge(paid,on='installment_id',how='left'); due.amount_inr=due.amount_inr.fillna(0)
    overdue=due[due.amount_inr<due.installment_due_amount-.01].groupby('loan_id',as_index=False).due_date.min()
    expected_dpd=pd.DataFrame({'loan_id':overdue.loan_id,'derived_dpd':(pd.Timestamp(asof)-pd.to_datetime(overdue.due_date)).dt.days})
    observed=pd.read_csv(RAW/'loan_monthly.csv'); observed=observed[observed.reporting_date==asof][['loan_id','dpd']]
    checked=observed.merge(expected_dpd,on='loan_id',how='left'); checked.derived_dpd=checked.derived_dpd.fillna(0)
    discrepancies=checked[checked.dpd!=checked.derived_dpd].copy()
    discrepancies['reporting_date']=asof
    discrepancies.rename(columns={'dpd':'reported_dpd','derived_dpd':'corrected_dpd'},inplace=True)
    discrepancies[['loan_id','reporting_date','reported_dpd','corrected_dpd']].to_csv(OUT/'dpd_discrepancies.csv',index=False)
    findings.append({'issue':'stale reported DPD','count':len(discrepancies)})
    pd.DataFrame(summaries).to_csv(OUT/'profiling_summary.csv',index=False); pd.DataFrame(findings).to_csv(OUT/'profiling_findings.csv',index=False)
    print(pd.DataFrame(summaries).to_string(index=False)); print(pd.DataFrame(findings).to_string(index=False))
if __name__=='__main__': main()
