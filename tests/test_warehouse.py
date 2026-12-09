"""Detectors and curated invariants. Run generator and pipeline first."""
from pathlib import Path
import sqlite3, pandas as pd, pytest
ROOT=Path(__file__).resolve().parents[1]; RAW=ROOT/'data/raw'; DB=ROOT/'outputs/warehouse_full.sqlite'
@pytest.fixture(scope='module')
def c():
    if not DB.exists(): pytest.skip('run generator and pipeline first')
    db=sqlite3.connect(DB); yield db; db.close()
def val(c,q): return c.execute(q).fetchone()[0]
def test_raw_duplicate_loan_detected(): assert pd.read_csv(RAW/'loans.csv').loan_id.duplicated().sum()>=1
def test_raw_duplicate_transaction_detected(): assert pd.read_csv(RAW/'payments.csv').transaction_id.duplicated().sum()>=1
def test_mixed_units_detected(): assert (pd.read_csv(RAW/'payments.csv').amount_unit=='PAISE').any()
def test_orphan_detected(c): assert val(c,'select count(*) from qa_quarantined_payments')>=1
def test_missing_branch_month_flagged(c): assert val(c,"select count(*) from qa_branch_month_completeness where branch_code='BR0101' and month='2025-06' and is_complete=0")>=1
def test_stale_dpd_seeded():
    d=pd.read_csv(RAW/'loan_monthly.csv'); assert ((d.reporting_date=='2025-04-30') & (d.dpd>=45)).any()
def test_stale_dpd_rows_quarantined(c): assert val(c,'select count(*) from qa_stale_dpd')>=1
def test_unique_loan_dimension(c): assert val(c,'select count(*)-count(distinct loan_id) from dim_loan')==0
def test_positive_principal(c): assert val(c,'select count(*) from dim_loan where principal_amount<=0')==0
def test_positive_tenure(c): assert val(c,'select count(*) from dim_loan where tenure_months<=0')==0
def test_branch_ref_resolves(c): assert val(c,'select count(*) from fact_repayment_month f left join dim_branch d using(branch_code) where d.branch_code is null')==0
def test_state_ref_resolves(c): assert val(c,'select count(*) from fact_repayment_month f left join dim_state d using(state_name) where d.state_name is null')==0
def test_product_ref_resolves(c): assert val(c,'select count(*) from fact_repayment_month f left join dim_loan_product d using(loan_product) where d.loan_product is null')==0
def test_segment_ref_resolves(c): assert val(c,'select count(*) from fact_repayment_month f left join dim_borrower_segment d using(borrower_segment) where d.borrower_segment is null')==0
def test_payment_channel_dimension_resolves(c): assert val(c,'select count(*) from fact_payment f left join dim_payment_channel d using(payment_channel) where d.payment_channel is null')==0
def test_designated_installment_resolves_to_same_loan(c): assert val(c,'select count(*) from fact_payment p left join raw_loan_installments i using(installment_id) where i.loan_id is null or i.loan_id<>p.loan_id')==0
def test_designated_installment_is_not_future_due(c): assert val(c,'select count(*) from stg_payments p join raw_loan_installments i using(installment_id) where p.payment_date<i.due_date')==0
def test_designated_installment_payments_do_not_overallocate(c): assert val(c,'select count(*) from (select i.installment_id,i.installment_due_amount from raw_loan_installments i left join stg_payments p using(installment_id) group by i.installment_id,i.installment_due_amount having cast(round(coalesce(sum(p.amount_inr),0)*100) as integer)>cast(round(i.installment_due_amount*100) as integer)+1)')==0
def test_no_curated_orphans(c): assert val(c,'select count(*) from fact_payment f left join dim_loan l using(loan_id) where l.loan_id is null')==0
def test_unique_month_grain(c): assert val(c,'select count(*) from (select loan_id,reporting_date,count(*) n from fact_repayment_month group by 1,2 having n>1)')==0
def test_unique_payment_grain(c): assert val(c,'select count(*)-count(distinct transaction_id) from fact_payment')==0
def test_payment_positive(c): assert val(c,'select count(*) from fact_payment where amount_inr<=0')==0
def test_payment_inr_normalized(c): assert val(c,'select count(*) from fact_payment where amount_inr>10000000')==0
def test_paise_conversion_exact(c): assert val(c,"select count(*) from raw_payments p join fact_payment f using(transaction_id) where p.amount_unit='PAISE' and abs(f.amount_inr-cast(p.amount_raw as real)/100.0)>.01") == 0
def test_installments_paid_le_due(c): assert val(c,'select count(*) from fact_repayment_month where instalments_paid_month>instalments_due_month')==0
def test_first_due_date_matches_schedule(c): assert val(c,"select count(*) from (select l.loan_id from dim_loan l join raw_loan_installments i using(loan_id) group by l.loan_id,l.first_due_date having min(i.due_date)<>l.first_due_date)")==0
def test_month_on_book_matches_first_due_date(c): assert val(c,"select count(*) from fact_repayment_month f join dim_loan l using(loan_id) where f.mob <> (12*(cast(substr(f.reporting_date,1,4) as int)-cast(substr(l.first_due_date,1,4) as int))+cast(substr(f.reporting_date,6,2) as int)-cast(substr(l.first_due_date,6,2) as int)+1)")==0
def test_contract_principal_reconciles(c): assert val(c,'select count(*) from (select loan_id from raw_loan_installments group by loan_id having abs(sum(principal_due)-(select principal_amount from dim_loan l where l.loan_id=raw_loan_installments.loan_id))>.02)')==0
def test_vintage_mob_starts_at_first_due(c): assert val(c,"select count(*) from kpi_vintage where mob<1") == 0
def test_complete_branch_months_reconcile(c): assert val(c,'select count(*) from qa_branch_month_completeness where is_complete=1 and abs(variance)>.02') == 0
def test_dpd_nonnegative(c): assert val(c,'select count(*) from fact_repayment_month where dpd<0')==0
def test_closed_loans_have_zero_balance(c): assert val(c,"select count(*) from fact_repayment_month where loan_status='CLOSED' and abs(principal_outstanding_inr)>.01") == 0
def test_default_status_is_90_plus_dpd(c): assert val(c,"select count(*) from fact_repayment_month where (loan_status='DEFAULTED')<>(dpd>=90)") == 0
def test_outstanding_bounds(c): assert val(c,'select count(*) from fact_repayment_month where principal_outstanding_inr<0 or principal_outstanding_inr> (select principal_amount from dim_loan l where l.loan_id=fact_repayment_month.loan_id)+.01')==0
def test_par_order(c): assert val(c,'select count(*) from kpi_portfolio_health where par90>par30 or par30>100')==0
def test_digital_shares_bounds(c): assert val(c,'select count(*) from kpi_digital_monthly where digital_share_value<0 or digital_share_value>100 or digital_share_count<0 or digital_share_count>100')==0
def test_channel_reconciles(c): assert abs(val(c,'select sum(total_inr)-(select sum(amount_inr) from fact_payment) from kpi_channel_average'))<.02
def test_vintage_cohorts_positive(c): assert val(c,'select count(*) from kpi_vintage where cohort_loans<=0')==0
def test_kpi_no_infinities(c): assert val(c,"select count(*) from kpi_portfolio_health where par30 is not null and abs(par30)>100") == 0
