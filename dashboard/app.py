"""Four-view Streamlit dashboard; every measure is queried from the SQLite mart."""
from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st

DB=Path(__file__).resolve().parents[1]/'outputs/warehouse_full.sqlite'
st.set_page_config(page_title='Financial Inclusion Analytics',layout='wide')
st.title('Financial Inclusion Analytics')
st.caption('Task 10 | Synthetic portfolio and collections warehouse | Monetary values in INR')
if not DB.exists(): st.error('Build the warehouse first with `python src/run_pipeline.py`.'); st.stop()

con=sqlite3.connect(DB)
states=pd.read_sql_query('select state_name from dim_state order by state_name',con).state_name.tolist()
products=pd.read_sql_query('select loan_product from dim_loan_product order by loan_product',con).loan_product.tolist()
branches=pd.read_sql_query('select branch_code,branch_name,state_name from dim_branch order by branch_name',con)
dates=pd.read_sql_query('select distinct reporting_date from fact_repayment_month order by reporting_date',con).reporting_date.tolist()
with st.sidebar:
    st.header('Portfolio filters')
    state_choice=st.selectbox('State',['All states']+states)
    branch_set=branches if state_choice=='All states' else branches[branches.state_name==state_choice]
    branch_choice=st.selectbox('Branch',['All branches']+branch_set.branch_code.tolist(),format_func=lambda x: 'All branches' if x=='All branches' else branch_set.set_index('branch_code').branch_name.get(x,x))
    product_choice=st.selectbox('Loan product',['All products']+products)
    report_date=st.select_slider('Reporting month-end',options=dates,value=dates[-1])

clauses=[]; params=[]
if state_choice!='All states': clauses.append('state_name=?'); params.append(state_choice)
if branch_choice!='All branches': clauses.append('branch_code=?'); params.append(branch_choice)
if product_choice!='All products': clauses.append('loan_product=?'); params.append(product_choice)
where=(' WHERE '+' AND '.join(clauses)) if clauses else ''
filter_params=tuple(params)
health_sql=f'''SELECT reporting_date,COUNT(DISTINCT loan_id) loans,SUM(principal_outstanding_inr) outstanding,
 SUM(CASE WHEN dpd>=30 THEN principal_outstanding_inr ELSE 0 END) par30_bal,
 SUM(CASE WHEN dpd>=90 THEN principal_outstanding_inr ELSE 0 END) par90_bal
 FROM fact_repayment_month{where} GROUP BY reporting_date ORDER BY reporting_date'''
health=pd.read_sql_query(health_sql,con,params=filter_params)
health['par30']=100*health.par30_bal/health.outstanding.where(health.outstanding!=0)
health['par90']=100*health.par90_bal/health.outstanding.where(health.outstanding!=0)
selected=health[health.reporting_date==report_date]
if selected.empty: st.warning('No portfolio records match these filters for the selected date.'); con.close(); st.stop()
r=selected.iloc[0]

tabs=st.tabs(['Portfolio health','Collection efficiency','Repayment vintage','Digital collections'])
with tabs[0]:
    a,b,c=st.columns(3); a.metric('Outstanding principal',f"₹{r.outstanding:,.0f}"); b.metric('PAR30',f'{r.par30:.2f}%'); c.metric('PAR90',f'{r.par90:.2f}%')
    st.caption(f"Loans in filtered portfolio: {int(r.loans):,}. PAR is balance weighted; the denominator is outstanding principal.")
    st.line_chart(health.set_index('reporting_date')[['par30','par90']])
    st.bar_chart(health.set_index('reporting_date')[['par30_bal','par90_bal']])
    st.download_button('Download filtered portfolio KPIs',health.to_csv(index=False),'portfolio_kpis.csv','text/csv')

with tabs[1]:
    efficiency=pd.read_sql_query(f'''SELECT reporting_date,branch_code,state_name,SUM(amount_paid_month_inr) collections,
      SUM(opening_arrears+amount_due_month_inr) demand FROM fact_repayment_month{where} GROUP BY 1,2,3''',con,params=filter_params)
    efficiency['efficiency']=100*efficiency.collections/efficiency.demand.where(efficiency.demand!=0)
    current=efficiency[efficiency.reporting_date==report_date].copy()
    state_perf=current.groupby('state_name',as_index=False)[['collections','demand']].sum()
    state_perf['efficiency']=100*state_perf.collections/state_perf.demand.where(state_perf.demand!=0)
    branch_perf=current.groupby('branch_code',as_index=False)[['collections','demand']].sum()
    branch_perf['efficiency']=100*branch_perf.collections/branch_perf.demand.where(branch_perf.demand!=0)
    st.caption('Collection efficiency = current-period collections ÷ (opening arrears + current scheduled dues). Ratios are weighted from additive amounts.')
    st.subheader('By state'); st.bar_chart(state_perf.set_index('state_name')[['efficiency']])
    st.subheader('By branch'); st.bar_chart(branch_perf.set_index('branch_code')[['efficiency']])
    st.line_chart(efficiency.groupby('reporting_date')[['collections','demand']].sum())
    st.download_button('Download filtered efficiency',current.to_csv(index=False),'collection_efficiency.csv','text/csv')

with tabs[2]:
    vintage=pd.read_sql_query(f'''SELECT cohort_month,mob,SUM(amount_due_cum_inr) cumulative_due,
      SUM(amount_paid_cum_inr) cumulative_collections FROM fact_repayment_month{where} GROUP BY 1,2 ORDER BY 1,2''',con,params=filter_params)
    vintage['vintage_pct']=100*vintage.cumulative_collections/vintage.cumulative_due.where(vintage.cumulative_due!=0)
    st.caption('MOB 1 is the first scheduled installment month. Cohorts include closed and defaulted loans; only observed MOBs are shown.')
    cohorts=sorted(vintage.cohort_month.unique()); selected_cohorts=st.multiselect('Disbursement cohorts',cohorts,default=cohorts[-4:])
    chosen=vintage[vintage.cohort_month.isin(selected_cohorts)]
    if not chosen.empty: st.line_chart(chosen.pivot(index='mob',columns='cohort_month',values='vintage_pct'))
    st.dataframe(vintage.pivot(index='cohort_month',columns='mob',values='vintage_pct'),use_container_width=True)
    st.download_button('Download filtered vintage table',vintage.to_csv(index=False),'repayment_vintage.csv','text/csv')

with tabs[3]:
    digital=pd.read_sql_query(f'''SELECT substr(payment_date,1,7) month,
      SUM(CASE WHEN is_digital=1 THEN amount_inr ELSE 0 END) digital_value,SUM(amount_inr) total_value,
      SUM(is_digital) digital_count,COUNT(*) total_count FROM fact_payment{where} GROUP BY 1 ORDER BY 1''',con,params=filter_params)
    digital['digital_share_value']=100*digital.digital_value/digital.total_value.where(digital.total_value!=0)
    digital['digital_share_count']=100*digital.digital_count/digital.total_count.where(digital.total_count!=0)
    digital['mom_value_growth']=100*digital.digital_value.pct_change()
    digital['mom_count_growth']=100*digital.digital_count.pct_change()
    digital['yoy_value_growth']=100*(digital.digital_value-digital.digital_value.shift(12))/digital.digital_value.shift(12).where(digital.digital_value.shift(12)!=0)
    digital['yoy_count_growth']=100*(digital.digital_count-digital.digital_count.shift(12))/digital.digital_count.shift(12).where(digital.digital_count.shift(12)!=0)
    if not digital.empty:
        latest=digital.iloc[-1]
        cols=st.columns(6)
        cols[0].metric('Digital share · value',f"{latest.digital_share_value:.1f}%")
        cols[1].metric('Digital share · count',f"{latest.digital_share_count:.1f}%")
        cols[2].metric('Value · MoM',f"{latest.mom_value_growth:.1f}%" if pd.notna(latest.mom_value_growth) else 'N/A')
        cols[3].metric('Count · MoM',f"{latest.mom_count_growth:.1f}%" if pd.notna(latest.mom_count_growth) else 'N/A')
        cols[4].metric('Value · YoY',f"{latest.yoy_value_growth:.1f}%" if pd.notna(latest.yoy_value_growth) else 'N/A')
        cols[5].metric('Count · YoY',f"{latest.yoy_count_growth:.1f}%" if pd.notna(latest.yoy_count_growth) else 'N/A')
    avgs=pd.read_sql_query(f'''SELECT payment_channel,SUM(amount_inr) total_inr,COUNT(*) payment_count,AVG(amount_inr) avg_payment_inr
      FROM fact_payment{where} GROUP BY payment_channel''',con,params=filter_params)
    st.caption('Every non-cash channel is digital. MoM and YoY growth compare digital value or payment count; first/zero-base periods are undefined.')
    st.line_chart(digital.set_index('month')[['digital_share_value','digital_share_count']])
    st.line_chart(digital.set_index('month')[['digital_value','digital_count']])
    st.dataframe(avgs,use_container_width=True)
    gaps=pd.read_sql_query('select branch_code,month,core_amount,feed_amount,variance from qa_branch_month_completeness where is_complete=0',con)
    if branch_choice!='All branches': gaps=gaps[gaps.branch_code==branch_choice]
    if state_choice!='All states': gaps=gaps[gaps.branch_code.isin(branch_set.branch_code)]
    if not gaps.empty:
        for g in gaps.itertuples():
            st.warning(f"Transaction source incomplete for {g.branch_code} — {g.month}. Channel totals are observed values and may understate actual collections.")
        st.dataframe(gaps,use_container_width=True)
    st.download_button('Download filtered digital trends',digital.to_csv(index=False),'digital_collections.csv','text/csv')
con.close()
