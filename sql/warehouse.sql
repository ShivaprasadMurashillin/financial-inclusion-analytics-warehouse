DROP TABLE IF EXISTS stg_loans;
CREATE TABLE stg_loans AS SELECT loan_id,borrower_id,state_code,state_name,branch_code,branch_name,
 loan_product_id,loan_product,borrower_segment,repayment_profile,
 CASE WHEN substr(disbursement_date,3,1)='-' THEN substr(disbursement_date,7,4)||'-'||substr(disbursement_date,4,2)||'-'||substr(disbursement_date,1,2) ELSE disbursement_date END disbursement_date,
 principal_amount,annual_interest_rate,tenure_months,risk_rate,source_system,instalment_amount,
 CASE WHEN substr(first_due_date,3,1)='-' THEN substr(first_due_date,7,4)||'-'||substr(first_due_date,4,2)||'-'||substr(first_due_date,1,2) ELSE first_due_date END first_due_date
 FROM (SELECT *, ROW_NUMBER() OVER(PARTITION BY loan_id ORDER BY rowid) rn FROM raw_loans) WHERE rn=1;
CREATE UNIQUE INDEX idx_stg_loans_id ON stg_loans(loan_id);
CREATE INDEX IF NOT EXISTS idx_raw_installments_loan_due ON raw_loan_installments(loan_id,due_date,installment_id);
CREATE INDEX IF NOT EXISTS idx_raw_payments_installment_date ON raw_payments(installment_id,payment_date,transaction_id);
DROP TABLE IF EXISTS stg_payments;
CREATE TABLE stg_payments AS SELECT p.transaction_id,p.source_transaction_ref,p.loan_id,p.installment_id,p.payment_date,p.payment_channel,
 CASE WHEN p.amount_unit='PAISE' THEN CAST(p.amount_raw AS REAL)/100.0 ELSE CAST(p.amount_raw AS REAL) END amount_inr,
 p.amount_unit,p.source_system,l.branch_code,l.state_name,l.loan_product,l.borrower_segment,
 CASE WHEN p.payment_channel='Cash' THEN 0 ELSE 1 END is_digital
 FROM (SELECT * FROM (SELECT *,ROW_NUMBER() OVER(PARTITION BY transaction_id ORDER BY rowid) rn FROM raw_payments) WHERE rn=1) p
 JOIN stg_loans l USING(loan_id) WHERE p.transaction_status='SUCCESS';
CREATE INDEX idx_stg_payments_installment_date ON stg_payments(installment_id,payment_date);
DROP VIEW IF EXISTS stg_monthly;
DROP TABLE IF EXISTS qa_quarantined_payments;
CREATE TABLE qa_quarantined_payments AS SELECT p.* FROM raw_payments p LEFT JOIN stg_loans l USING(loan_id) WHERE l.loan_id IS NULL;
DROP TABLE IF EXISTS qa_duplicate_payments;
CREATE TABLE qa_duplicate_payments AS SELECT * FROM raw_payments WHERE transaction_id IN (SELECT transaction_id FROM raw_payments GROUP BY transaction_id HAVING COUNT(*)>1);
DROP TABLE IF EXISTS qa_branch_month_completeness;
CREATE TABLE qa_branch_month_completeness AS
 WITH months AS (SELECT DISTINCT substr(reporting_date,1,7) month FROM raw_loan_monthly),
 expected AS (SELECT DISTINCT branch_code,month FROM raw_loan_monthly JOIN months WHERE substr(reporting_date,1,7)=month),
 tx AS (SELECT branch_code,substr(payment_date,1,7) month,COUNT(*) tx_count,SUM(amount_inr) feed_amount FROM stg_payments GROUP BY 1,2),
 core AS (SELECT m.branch_code,substr(m.reporting_date,1,7) month,SUM(m.amount_paid_month) core_amount FROM raw_loan_monthly m JOIN stg_loans l USING(loan_id) GROUP BY 1,2)
 SELECT e.branch_code,e.month,COALESCE(tx.tx_count,0) transaction_count,COALESCE(core.core_amount,0) core_amount,COALESCE(tx.feed_amount,0) feed_amount,
 CASE WHEN COALESCE(tx.tx_count,0)=0 AND COALESCE(core.core_amount,0)>0 THEN 0 ELSE 1 END is_complete,
 COALESCE(core.core_amount,0)-COALESCE(tx.feed_amount,0) variance
 FROM expected e LEFT JOIN tx USING(branch_code,month) LEFT JOIN core USING(branch_code,month);
CREATE VIEW stg_monthly AS SELECT m.*,l.branch_code,l.state_name,l.loan_product,l.borrower_segment,l.disbursement_date,l.first_due_date,l.principal_amount,
 COALESCE(q.corrected_dpd,m.dpd) dpd_corrected FROM raw_loan_monthly m JOIN stg_loans l USING(loan_id)
 LEFT JOIN qa_stale_dpd q ON q.loan_id=m.loan_id AND q.reporting_date=m.reporting_date;
DROP TABLE IF EXISTS dim_state; CREATE TABLE dim_state AS SELECT DISTINCT state_name FROM stg_loans;
DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date AS WITH RECURSIVE dates(d) AS (SELECT MIN(reporting_date) FROM raw_loan_monthly UNION ALL SELECT date(d,'+1 day') FROM dates WHERE d<(SELECT MAX(reporting_date) FROM raw_loan_monthly))
 SELECT d calendar_date,CAST(substr(d,1,4) AS INT) year,CAST(substr(d,6,2) AS INT) month,CAST(strftime('%d',d) AS INT) day,strftime('%Y-%m',d) year_month,
 CASE WHEN d=date(d,'start of month','+1 month','-1 day') THEN 1 ELSE 0 END is_month_end FROM dates;
DROP TABLE IF EXISTS dim_branch; CREATE TABLE dim_branch AS SELECT DISTINCT branch_code,branch_name,state_name FROM stg_loans;
DROP TABLE IF EXISTS dim_loan_product; CREATE TABLE dim_loan_product AS SELECT DISTINCT loan_product FROM stg_loans;
DROP TABLE IF EXISTS dim_borrower_segment; CREATE TABLE dim_borrower_segment AS SELECT DISTINCT borrower_segment FROM stg_loans;
DROP TABLE IF EXISTS dim_payment_channel; CREATE TABLE dim_payment_channel AS SELECT DISTINCT payment_channel,
 CASE WHEN payment_channel='Cash' THEN 0 ELSE 1 END is_digital FROM stg_payments;
DROP TABLE IF EXISTS dim_loan; CREATE TABLE dim_loan AS SELECT loan_id,borrower_id,disbursement_date,principal_amount,tenure_months,instalment_amount,first_due_date,branch_code,loan_product,borrower_segment,repayment_profile FROM stg_loans;
CREATE UNIQUE INDEX idx_dim_loan_id ON dim_loan(loan_id);
DROP TABLE IF EXISTS fact_repayment_month;
CREATE TABLE fact_repayment_month AS SELECT loan_id,reporting_date,branch_code,state_name,loan_product,borrower_segment,instalments_due_month,instalments_paid_month,
 amount_due_month amount_due_month_inr,amount_paid_month amount_paid_month_inr,opening_arrears,
 amount_due_cum amount_due_cum_inr,amount_paid_cum amount_paid_cum_inr,principal_outstanding principal_outstanding_inr,
 dpd_corrected dpd,loan_status,
 12*(CAST(substr(reporting_date,1,4) AS INT)-CAST(substr(first_due_date,1,4) AS INT))+
 (CAST(substr(reporting_date,6,2) AS INT)-CAST(substr(first_due_date,6,2) AS INT))+1 mob,
 substr(disbursement_date,1,7) cohort_month
 FROM stg_monthly;
DROP TABLE IF EXISTS fact_payment;
CREATE TABLE fact_payment AS SELECT transaction_id,loan_id,installment_id,payment_date,branch_code,state_name,loan_product,borrower_segment,payment_channel,amount_inr,is_digital,source_system FROM stg_payments;
DROP VIEW IF EXISTS kpi_portfolio_health;
CREATE VIEW kpi_portfolio_health AS SELECT reporting_date,SUM(principal_outstanding_inr) outstanding_inr,
 SUM(CASE WHEN dpd>=30 THEN principal_outstanding_inr ELSE 0 END) par30_balance,
 SUM(CASE WHEN dpd>=90 THEN principal_outstanding_inr ELSE 0 END) par90_balance,
 100.0*SUM(CASE WHEN dpd>=30 THEN principal_outstanding_inr ELSE 0 END)/NULLIF(SUM(principal_outstanding_inr),0) par30,
 100.0*SUM(CASE WHEN dpd>=90 THEN principal_outstanding_inr ELSE 0 END)/NULLIF(SUM(principal_outstanding_inr),0) par90
 FROM fact_repayment_month GROUP BY reporting_date;
DROP VIEW IF EXISTS kpi_collection_efficiency;
CREATE VIEW kpi_collection_efficiency AS SELECT reporting_date,branch_code,state_name,SUM(amount_paid_month_inr) collections,
 SUM(opening_arrears+amount_due_month_inr) demand,100.0*SUM(amount_paid_month_inr)/NULLIF(SUM(opening_arrears+amount_due_month_inr),0) efficiency
 FROM fact_repayment_month GROUP BY reporting_date,branch_code,state_name;
DROP VIEW IF EXISTS kpi_vintage;
CREATE VIEW kpi_vintage AS SELECT cohort_month,mob,SUM(amount_due_cum_inr) cumulative_due,SUM(amount_paid_cum_inr) cumulative_collections,
 100.0*SUM(amount_paid_cum_inr)/NULLIF(SUM(amount_due_cum_inr),0) vintage_pct,COUNT(DISTINCT loan_id) cohort_loans
 FROM fact_repayment_month WHERE mob>=1 AND amount_due_cum_inr>0 GROUP BY cohort_month,mob;
DROP VIEW IF EXISTS kpi_digital_monthly;
CREATE VIEW kpi_digital_monthly AS WITH m AS (SELECT substr(payment_date,1,7) month,
 SUM(CASE WHEN is_digital=1 THEN amount_inr ELSE 0 END) digital_value,SUM(amount_inr) total_value,
 SUM(is_digital) digital_count,COUNT(*) total_count FROM fact_payment GROUP BY 1)
 SELECT *,100.0*digital_value/NULLIF(total_value,0) digital_share_value,100.0*digital_count/NULLIF(total_count,0) digital_share_count,
 100.0*(digital_value-LAG(digital_value) OVER(ORDER BY month))/NULLIF(LAG(digital_value) OVER(ORDER BY month),0) mom_value_growth,
 100.0*(digital_count-LAG(digital_count) OVER(ORDER BY month))/NULLIF(LAG(digital_count) OVER(ORDER BY month),0) mom_count_growth,
 100.0*(digital_value-LAG(digital_value,12) OVER(ORDER BY month))/NULLIF(LAG(digital_value,12) OVER(ORDER BY month),0) yoy_value_growth,
 100.0*(digital_count-LAG(digital_count,12) OVER(ORDER BY month))/NULLIF(LAG(digital_count,12) OVER(ORDER BY month),0) yoy_count_growth FROM m;
DROP VIEW IF EXISTS kpi_channel_average;
CREATE VIEW kpi_channel_average AS SELECT payment_channel,SUM(amount_inr) total_inr,COUNT(*) payment_count,AVG(amount_inr) avg_payment_inr FROM fact_payment GROUP BY payment_channel;
