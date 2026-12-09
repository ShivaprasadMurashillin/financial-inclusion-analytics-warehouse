"""Vectorized, deterministic synthetic source generator for Task 10.

Default scale is 60,000 loans. DVARA_N_LOANS is only a smoke-test override.
The source provides scheduled-installment-tagged events; DPD and principal are
derived at each month end from each installment's actual settled amount.
"""
from pathlib import Path
import json
import os
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'data'/'raw'
N=int(os.environ.get('DVARA_N_LOANS','60000')); SEED=42
START=pd.Timestamp('2024-01-01'); END=pd.Timestamp('2026-10-31')
STATES=['Karnataka','Maharashtra','Telangana','Andhra Pradesh','Tamil Nadu']
PRODUCTS=['Agriculture','Microenterprise','Small Business','Personal']
SEGMENTS=['Rural','Semi-Urban','Urban','Women-Led Enterprise','Small Business Owner']
TENURES=[6,12,18,24]; MAX_TENURE=max(TENURES)

def main():
    OUT.mkdir(parents=True,exist_ok=True); rng=np.random.default_rng(SEED)
    branches=[(f'BR{s:02}{b:02}',f'{state} Branch {b}',state,f'S{s:02}') for s,state in enumerate(STATES,1) for b in range(1,5)]
    pidx=rng.choice(4,N,p=[.28,.30,.22,.20]); bidx=rng.integers(0,20,N); sidx=rng.integers(0,5,N)
    disb=pd.to_datetime(rng.integers(START.value//86400000000000,pd.Timestamp('2026-01-01').value//86400000000000,N),unit='D')
    tenure=rng.choice(TENURES,N,p=[.15,.35,.25,.25])
    principal=np.round(np.choose(pidx,[rng.uniform(15000,80000,N),rng.uniform(20000,120000,N),rng.uniform(50000,300000,N),rng.uniform(10000,100000,N)]),2)
    rates=np.choose(pidx,[.18,.22,.19,.24])+rng.normal(0,.01,N); rates=np.clip(rates,.10,.35)
    branch_factor=np.array([.82,.90,1.,1.08,1.17]*4)
    risk=np.choose(pidx,[.13,.16,.10,.19])*branch_factor[bidx]+np.where(sidx==0,.025,0); risk=np.clip(risk,.04,.42)
    persistent_default_p=np.choose(pidx,[.025,.040,.030,.055])*branch_factor[bidx]+np.where(sidx==0,.008,0)
    persistent_default=rng.random(N)<persistent_default_p
    default_start=np.array([rng.integers(3,int(t)+1) if t>=3 else int(t)+1 for t in tenure])
    profile=np.select([persistent_default,risk>=.20,risk>=.15,risk>=.11],
        ['PERSISTENT_DEFAULT','HIGH_RISK','IRREGULAR','OCCASIONALLY_LATE'],'REGULAR')
    loans=pd.DataFrame({'loan_id':[f'LN{i:06d}' for i in range(1,N+1)],'borrower_id':[f'BW{i:06d}' for i in range(1,N+1)],
        'state_code':[branches[i][3] for i in bidx],'state_name':[branches[i][2] for i in bidx],
        'branch_code':[branches[i][0] for i in bidx],'branch_name':[branches[i][1] for i in bidx],
        'loan_product_id':[f'P{x+1:02}' for x in pidx],'loan_product':np.array(PRODUCTS)[pidx],
        'borrower_segment':np.array(SEGMENTS)[sidx],'repayment_profile':profile,'disbursement_date':disb.strftime('%Y-%m-%d'),
        'principal_amount':principal,'annual_interest_rate':np.round(rates,4),'tenure_months':tenure,
        'risk_rate':risk,'source_system':'CORE'})
    monthly_rate=rates/12
    emi=np.round(principal*monthly_rate/(1-(1+monthly_rate)**(-tenure)),2)
    loans['instalment_amount']=emi
    disb_eom=disb+pd.offsets.MonthEnd(0)
    loans['first_due_date']=(disb_eom+pd.offsets.MonthEnd(1)).strftime('%Y-%m-%d')

    # Fixed-width installment and payment matrices make monthly snapshots vectorized.
    due_dates=np.full((N,MAX_TENURE),np.datetime64('NaT','ns'),dtype='datetime64[ns]')
    due_amt=np.zeros((N,MAX_TENURE)); due_int=np.zeros_like(due_amt); due_prin=np.zeros_like(due_amt)
    pay1_date=np.full_like(due_dates,np.datetime64('NaT','ns')); pay2_date=np.full_like(due_dates,np.datetime64('NaT','ns'))
    pay1_amt=np.zeros_like(due_amt); pay2_amt=np.zeros_like(due_amt)
    schedule_parts=[]; payment_parts=[]; transaction_no=0; opening=principal.copy()
    pdate_base=pd.Timestamp('2024-01-01'); span=(END-pdate_base).days
    for k in range(1,MAX_TENURE+1):
        ix=np.flatnonzero(tenure>=k)
        if not len(ix): continue
        ddate=pd.DatetimeIndex(disb_eom[ix])+pd.offsets.MonthEnd(k)
        interest=np.round(opening[ix]*rates[ix]/12,2)
        princ=np.minimum(opening[ix],np.round(emi[ix]-interest,2))
        if k==tenure[ix].max(): pass
        final=tenure[ix]==k; princ[final]=opening[ix][final]
        amount=np.round(princ+interest,2); closing=np.round(opening[ix]-princ,2); opening[ix]=closing
        due_dates[ix,k-1]=ddate.to_numpy(dtype='datetime64[ns]'); due_amt[ix,k-1]=amount; due_int[ix,k-1]=interest; due_prin[ix,k-1]=princ
        schedule_parts.append(pd.DataFrame({'installment_id':[f'LN{i+1:06d}-I{k:02d}' for i in ix],
            'loan_id':[f'LN{i+1:06d}' for i in ix],'installment_number':k,'due_date':ddate.strftime('%Y-%m-%d'),
            'installment_due_amount':amount,'interest_due':interest,'principal_due':princ}))
        eligible=ddate<=END
        # Most missed installments are cured in the next 1–3 months. A smaller
        # persistently unpaid share creates genuine long delinquency/default.
        is_default=persistent_default[ix] & (k>=default_start[ix])
        miss=(rng.random(len(ix)) < (.04+risk[ix]*.20)) | is_default
        cured=miss & ~is_default & (rng.random(len(ix))<.98)
        delay=np.zeros(len(ix),dtype=int)
        ordinary=~miss
        delay[ordinary]=rng.choice([0,8,18,28,38,65],ordinary.sum(),p=[.64,.10,.09,.08,.06,.03])
        delay[cured]=rng.choice([35,65,95],cured.sum(),p=[.60,.32,.08])
        has_payment=ordinary|cured
        pdate=ddate+pd.to_timedelta(delay,unit='D')
        valid=eligible & has_payment & (pdate<=END); k_payment_rows=[]
        for loc in np.flatnonzero(valid):
            loan_i=ix[loc]; amt=float(amount[loc]); month_index=k-1
            t=np.clip((pdate[loc]-pdate_base).days/span,0,1); digital=.35+.40*t
            channel=rng.choice(['UPI','Cash','Bank Transfer','Auto-Debit'],p=[.65*digital,1-digital,.25*digital,.10*digital])
            # Occasional split settlement is completed within the same cycle.
            partial=rng.random()<.08
            portions=[(.55*amt,pdate[loc]),(.45*amt,pdate[loc]+pd.Timedelta(days=15))] if partial else [(amt,pdate[loc])]
            for part,(cash,when) in enumerate(portions):
                if when>END: continue
                cash=round(float(cash),2)
                transaction_no+=1; txn=f'TX{transaction_no:09d}'; installment=f'LN{loan_i+1:06d}-I{k:02d}'
                k_payment_rows.append([txn,txn,f'LN{loan_i+1:06d}',installment,when.strftime('%Y-%m-%d'),cash,'INR','PAYMENT',channel,'SUCCESS'])
                if part==0: pay1_date[loan_i,month_index]=np.datetime64(when,'ns'); pay1_amt[loan_i,month_index]+=cash
                else: pay2_date[loan_i,month_index]=np.datetime64(when,'ns'); pay2_amt[loan_i,month_index]+=cash
        if k_payment_rows:
            payment_parts.append(pd.DataFrame(k_payment_rows,columns=['transaction_id','source_transaction_ref','loan_id','installment_id','payment_date','amount_raw','amount_unit','source_system','payment_channel','transaction_status']))

    sched=pd.concat(schedule_parts,ignore_index=True)
    payments=pd.concat(payment_parts,ignore_index=True)
    payments['amount_inr']=payments.amount_raw
    # Calendar snapshots are assembled month-by-month using vectorized matrices.
    month_ends=pd.date_range('2024-01-31',END,freq='ME'); prev_end=pd.Timestamp('2023-12-31')
    prev_due=np.zeros(N); prev_paid=np.zeros(N)
    valid_inst=~np.isnat(due_dates); snap_path=OUT/'loan_monthly.csv'; stale_ids=[]; end_status={}
    for month_i,mend in enumerate(month_ends):
        paid_to_date=(np.where((~np.isnat(pay1_date))&(pay1_date<=np.datetime64(mend)),pay1_amt,0)+np.where((~np.isnat(pay2_date))&(pay2_date<=np.datetime64(mend)),pay2_amt,0))
        due_mask=valid_inst&(due_dates<=np.datetime64(mend))
        applied=np.minimum(paid_to_date,due_amt)*due_mask
        due_cum=(due_amt*due_mask).sum(axis=1); paid_cum=applied.sum(axis=1)
        principal_paid=(np.minimum(due_prin,np.maximum(0,paid_to_date-due_int))*due_mask).sum(axis=1)
        po=np.maximum(0,np.round(principal-principal_paid,2)); po[po<=.01]=0.0
        unpaid=due_mask&(paid_to_date<due_amt-.01)
        oldest=np.min(np.where(unpaid,due_dates,np.datetime64('2262-04-11')),axis=1)
        dpd=np.where(unpaid.any(axis=1),np.maximum(0,(np.datetime64(mend)-oldest).astype('timedelta64[D]').astype('int32')),0)
        due_month=due_mask&(due_dates>np.datetime64(prev_end))
        due_m=(due_amt*due_month).sum(axis=1); due_count=due_month.sum(axis=1)
        p1=(~np.isnat(pay1_date))&(pay1_date>np.datetime64(prev_end))&(pay1_date<=np.datetime64(mend))
        p2=(~np.isnat(pay2_date))&(pay2_date>np.datetime64(prev_end))&(pay2_date<=np.datetime64(mend))
        collected=(pay1_amt*p1+pay2_amt*p2).sum(axis=1)
        prev_paid_i=(np.where((~np.isnat(pay1_date))&(pay1_date<=np.datetime64(prev_end)),pay1_amt,0)+np.where((~np.isnat(pay2_date))&(pay2_date<=np.datetime64(prev_end)),pay2_amt,0))
        newly_paid=((paid_to_date>=due_amt-.01)&due_month).sum(axis=1)
        status=np.select([dpd>=90,po<=.01,dpd>0],['DEFAULTED','CLOSED','DELINQUENT'],'CURRENT')
        active=(disb<=mend)
        part=pd.DataFrame({'loan_id':loans.loan_id[active].to_numpy(),'reporting_date':mend.strftime('%Y-%m-%d'),
            'amount_due_month':due_m[active].round(2),'amount_paid_month':collected[active].round(2),
            'opening_arrears':np.maximum(0,prev_due-prev_paid)[active].round(2),'amount_due_cum':due_cum[active].round(2),
            'amount_paid_cum':paid_cum[active].round(2),'principal_outstanding':po[active], 'dpd':dpd[active],
            'instalments_due_month':due_count[active].astype(int),'instalments_paid_month':newly_paid[active].astype(int),
            'loan_status':status[active],'source_system':'CORE','branch_code':loans.branch_code[active].to_numpy()})
        if mend==pd.Timestamp('2025-04-30'):
            stale_rows=part.index[part.dpd<45][:10]; part.loc[stale_rows,'dpd']+=60; stale_ids=part.loc[stale_rows,'loan_id'].tolist()
        if mend==END: end_status=part.loan_status.value_counts().to_dict()
        part.to_csv(snap_path,index=False,mode='w' if month_i==0 else 'a',header=month_i==0)
        prev_due,prev_paid=due_cum,paid_cum; prev_end=mend

    # Seeded defects are added only after clean sources have been materialized.
    loans.to_csv(OUT/'loans.csv',index=False); sched.to_csv(OUT/'loan_installments.csv',index=False)
    dup_loan=loans.iloc[[0]].copy(); pd.concat([loans,dup_loan]).to_csv(OUT/'loans.csv',index=False)
    if payments.empty: raise RuntimeError('Generator produced no payments')
    dup_payment=payments.iloc[[0]].copy(); payments=pd.concat([payments,dup_payment],ignore_index=True)
    unit_rows=payments.index[:max(1,len(payments)//100)]
    payments.loc[unit_rows,'amount_raw']=np.round(payments.loc[unit_rows,'amount_inr']*100).astype('int64'); payments.loc[unit_rows,'amount_unit']='PAISE'
    orphan={'transaction_id':'TXORPHAN0001','source_transaction_ref':'TXORPHAN0001','loan_id':'LN999999','installment_id':'LN999999-I01','payment_date':'2026-08-15','amount_raw':1000,'amount_inr':1000,'amount_unit':'INR','source_system':'PAYMENT','payment_channel':'UPI','transaction_status':'SUCCESS'}
    payments=pd.concat([payments,pd.DataFrame([orphan])],ignore_index=True)
    missing_branch='BR0101'; missing_month='2025-06'; pay_dt=pd.to_datetime(payments.payment_date)
    loan_ids=set(loans.loc[loans.branch_code==missing_branch,'loan_id'])
    missing_mask=payments.loan_id.isin(loan_ids)&pay_dt.dt.strftime('%Y-%m').eq(missing_month)
    missing_count=int(missing_mask.sum()); payments=payments.loc[~missing_mask].copy()
    mixed_unit_rows=int((payments.amount_unit=='PAISE').sum())
    payments.to_csv(OUT/'payments.csv',index=False)
    manifest={'issues':[{'id':'D01','type':'duplicate loan rows','source':'loans.csv','rows':1,'keys':['LN000001'],'detection':'duplicate loan_id','treatment':'retain canonical first record'},
      {'id':'D02','type':'duplicate payment transaction','source':'payments.csv','rows':1,'keys':[str(dup_payment.iloc[0].transaction_id)],'detection':'duplicate transaction_id','treatment':'retain one canonical record'},
      {'id':'D03','type':'missing branch-month','source':'payments.csv','rows':missing_count,'keys':[missing_branch,missing_month],'detection':'expected branch-month vs observed feed','treatment':'flag incomplete; no imputation'},
      {'id':'D04','type':'mixed amount units','source':'payments.csv','rows':mixed_unit_rows,'keys':['amount_unit=PAISE'],'detection':'amount unit profiling','treatment':'divide paise by 100'},
      {'id':'D05','type':'orphan payment','source':'payments.csv','rows':1,'keys':['TXORPHAN0001'],'detection':'loan anti-join','treatment':'quarantine'},
      {'id':'D06','type':'stale reported DPD','source':'loan_monthly.csv','rows':len(stale_ids),'keys':stale_ids,'detection':'compare reported DPD to schedule/payment-derived DPD','treatment':'use recomputed DPD in curated fact'}]}
    (ROOT/'seed_manifest.json').write_text(json.dumps(manifest,indent=2))
    print(f'loans={N:,}; installments={len(sched):,}; payments={len(payments):,}; snapshots streamed; end_status={end_status}; missing_feed_rows={missing_count}')

if __name__=='__main__': main()
