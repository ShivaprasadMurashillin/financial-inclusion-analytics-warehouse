"""Render dashboard view previews directly from the final SQLite KPI views."""
from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "outputs" / "warehouse_full.sqlite"
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"figure.facecolor": "#f4f7fa", "axes.facecolor": "white", "font.family": "DejaVu Sans"})

with sqlite3.connect(DB) as con:
    health = pd.read_sql_query("SELECT * FROM kpi_portfolio_health ORDER BY reporting_date", con)
    coll = pd.read_sql_query("SELECT * FROM kpi_collection_efficiency WHERE reporting_date='2026-10-31' AND demand>0 ORDER BY efficiency DESC", con)
    vintage = pd.read_sql_query("SELECT * FROM kpi_vintage WHERE cohort_month IN ('2024-01','2024-07','2025-01','2025-07','2026-01') ORDER BY cohort_month,mob", con)
    digital = pd.read_sql_query("SELECT * FROM kpi_digital_monthly ORDER BY month", con)
    channel = pd.read_sql_query("SELECT * FROM kpi_channel_average ORDER BY payment_channel", con)
health.reporting_date = pd.to_datetime(health.reporting_date)

def finish(fig, name):
    fig.text(.985, .018, "Source: SQLite warehouse • Full-scale synthetic data • 31 Oct 2026", ha="right", color="#667789", fontsize=8)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight")
    plt.close(fig)

# 1. Portfolio health
fig, ax = plt.subplots(2, 1, figsize=(12, 7.2), gridspec_kw={"height_ratios":[2,1]})
fig.suptitle("Portfolio health", x=.06, y=.98, ha="left", fontsize=20, weight="bold", color="#153b57")
ax[0].plot(health.reporting_date, health.par30, color="#d76150", lw=2.3, label="PAR30")
ax[0].plot(health.reporting_date, health.par90, color="#7a5bb5", lw=2.3, label="PAR90")
ax[0].set_ylabel("Outstanding principal at risk (%)"); ax[0].legend(frameon=False, ncol=2); ax[0].grid(axis="y", alpha=.2)
ax[0].xaxis.set_major_locator(mdates.MonthLocator(interval=6)); ax[0].xaxis.set_major_formatter(mdates.DateFormatter('%b %Y')); ax[0].tick_params(axis='x',rotation=0)
last=health.iloc[-1]
ax[1].axis("off")
for x, label, value, color in [(0.05,"Outstanding principal",f"₹{last.outstanding_inr/1e6:,.1f}M","#153b57"),(0.39,"PAR30",f"{last.par30:.2f}%","#d76150"),(0.70,"PAR90",f"{last.par90:.2f}%","#7a5bb5")]:
    ax[1].text(x,.7,label,transform=ax[1].transAxes,fontsize=11,color="#667789")
    ax[1].text(x,.28,value,transform=ax[1].transAxes,fontsize=19,weight="bold",color=color)
fig.tight_layout(rect=[0,.04,1,.94]); finish(fig,"01_portfolio_health.png")

# 2. Collection efficiency
fig, ax = plt.subplots(1,2,figsize=(12,6.8),gridspec_kw={"width_ratios":[1.2,1]})
fig.suptitle("Collection efficiency | October 2026",x=.06,y=.98,ha="left",fontsize=20,weight="bold",color="#153b57")
state=coll.groupby('state_name')[['collections','demand']].sum(); state['eff']=100*state.collections/state.demand
state=state.sort_values('eff')
ax[0].barh(state.index,state.eff,color="#2c8b82"); ax[0].set_xlabel("Weighted collection efficiency (%)"); ax[0].grid(axis='x',alpha=.2)
top=coll.head(10).sort_values('efficiency')
ax[1].barh(top.branch_code,top.efficiency,color="#4c78a8"); ax[1].set_xlabel("Branch collection efficiency (%)"); ax[1].grid(axis='x',alpha=.2)
fig.tight_layout(rect=[0,.04,1,.93]); finish(fig,"02_collection_efficiency.png")

# 3. Vintage curves
fig,ax=plt.subplots(figsize=(12,6.5))
fig.suptitle("Repayment vintage | Cumulative collections / cumulative dues",x=.06,y=.98,ha="left",fontsize=18,weight="bold",color="#153b57")
for cohort,g in vintage.groupby('cohort_month'):
    ax.plot(g.mob,g.vintage_pct,marker='o',ms=3,lw=2,label=cohort)
ax.set_xlabel("Months on book (MOB; 1 = first scheduled due month)"); ax.set_ylabel("Cumulative repayment (%)")
ax.legend(title="Disbursement cohort",frameon=False,ncol=2); ax.grid(alpha=.2)
fig.tight_layout(rect=[0,.04,1,.93]); finish(fig,"03_repayment_vintage.png")

# 4. Digital collections
fig,ax=plt.subplots(2,2,figsize=(12,7.5))
fig.suptitle("Digital collections | Monthly channel analytics",x=.06,y=.985,ha="left",fontsize=20,weight="bold",color="#153b57")
ax[0,0].plot(digital.month,digital.digital_share_value, color="#267a9a",lw=2,label="Value share")
ax[0,0].plot(digital.month,digital.digital_share_count, color="#e28e45",lw=2,label="Payment-count share")
ax[0,0].set_ylabel("Digital share (%)"); ax[0,0].legend(frameon=False); ax[0,0].grid(alpha=.2)
ax[0,1].plot(digital.month,digital.digital_value/1e6,color="#267a9a",lw=2); ax[0,1].set_ylabel("Digital collections (₹ million)"); ax[0,1].grid(alpha=.2)
for chart in (ax[0,0], ax[0,1]):
    chart.set_xticks(range(0,len(digital),6)); chart.set_xticklabels([digital.month.iloc[i] for i in range(0,len(digital),6)],rotation=25,ha='right')
ax[1,0].bar(channel.payment_channel,channel.avg_payment_inr,color="#4c78a8"); ax[1,0].set_ylabel("Average payment size (INR)"); ax[1,0].tick_params(axis='x',rotation=15); ax[1,0].grid(axis='y',alpha=.2)
ax[1,1].axis('off'); first=digital.iloc[0]; last=digital.iloc[-1]
ax[1,1].text(.02,.78,f"Value share: {first.digital_share_value:.1f}% → {last.digital_share_value:.1f}%",fontsize=12,weight='bold',color="#153b57")
ax[1,1].text(.02,.58,f"Count share: {first.digital_share_count:.1f}% → {last.digital_share_count:.1f}%",fontsize=12,weight='bold',color="#153b57")
ax[1,1].text(.02,.30,"Feed completeness alert",fontsize=11,weight='bold',color="#b35c25")
ax[1,1].text(.02,.12,"BR0101 • June 2025 is incomplete; channel totals may understate collections.",wrap=True,fontsize=9,color="#667789")
fig.tight_layout(rect=[0,.04,1,.93]); finish(fig,"04_digital_collections.png")

print(f"Saved four warehouse-backed dashboard view previews to {OUT}")
