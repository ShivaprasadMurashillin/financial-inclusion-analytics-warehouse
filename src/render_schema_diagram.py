"""Render the implemented SQLite star schema as a portable PNG diagram."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "schema_diagram.png"
fig, ax = plt.subplots(figsize=(16, 9), dpi=180)
fig.patch.set_facecolor("#f6f8fb")
ax.set_facecolor("#f6f8fb")
ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.axis("off")

def box(x, y, w, h, title, body, face, edge, title_color="#183b56"):
    p = FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.025,rounding_size=0.12",linewidth=1.6,edgecolor=edge,facecolor=face,zorder=3)
    ax.add_patch(p)
    ax.text(x+.22,y+h-.30,title,ha="left",va="top",fontsize=12.2,fontweight="bold",color=title_color,zorder=4)
    ax.text(x+.22,y+h-.68,body,ha="left",va="top",fontsize=9.2,color="#314354",linespacing=1.38,zorder=4)
    return p

ax.text(.5,8.55,"Financial Inclusion Analytics Warehouse",fontsize=23,fontweight="bold",color="#153b57",ha="left")
ax.text(.52,8.16,"Implemented SQLite star schema • amounts are INR • natural-key joins",fontsize=11,color="#536a7c",ha="left")

# Dimension hub
hub=FancyBboxPatch((.45,2.20),5.4,5.45,boxstyle="round,pad=0.03,rounding_size=0.15",linewidth=1.7,edgecolor="#89a8bf",facecolor="#edf4f8",zorder=1)
ax.add_patch(hub)
ax.text(.75,7.35,"CONFORMED DIMENSIONS",fontsize=13,fontweight="bold",color="#28536e")
dims=[
    ("dim_date", "one row per calendar date; calendar attributes"),
    ("dim_state", "one row per state"),
    ("dim_branch", "one row per branch; linked to state"),
    ("dim_loan_product", "one row per loan product"),
    ("dim_borrower_segment", "one row per borrower segment"),
    ("dim_loan", "one row per canonical loan; borrower and terms"),
]
for i,(name,desc) in enumerate(dims):
    y=6.78-i*.70
    ax.text(.78,y,name,fontsize=9.0,fontweight="bold",color="#183b56",va="center")
    ax.text(3.25,y,desc,fontsize=7.3,color="#405668",va="center")

# Fact tables and declared grain
box(7.15,5.10,8.35,2.10,"fact_repayment_month",
    "Grain: one row per loan per reporting month-end\nKeys: loan_id, reporting_date, state, branch, product, segment\nMeasures: due / paid, arrears, principal outstanding, DPD, status",
    "#eaf4ff","#4384b7")
box(7.15,2.00,8.35,2.10,"fact_payment",
    "Grain: one row per accepted unique successful transaction\nKeys: transaction_id, loan_id, payment_date, state, branch, product, segment, channel\nMeasures: amount_inr, is_digital",
    "#eef8f2","#4a9672")

# Shared dimensions feed both facts; draw behind the boxes.
for y2 in (6.16,3.06):
    ax.add_patch(FancyArrowPatch((5.85,4.95),(7.08,y2),arrowstyle="-|>",mutation_scale=16,linewidth=2,color="#71899b",connectionstyle="arc3,rad=0.0",zorder=2))

# Payment channel is only relevant to the transaction fact.
box(.70,.35,4.95,1.15,"dim_payment_channel",
    "One row per channel • Cash is non-digital; other channels are digital",
    "#fff6e7","#c28a36")
ax.add_patch(FancyArrowPatch((5.70,.95),(7.08,2.45),arrowstyle="-|>",mutation_scale=16,linewidth=2,color="#c28a36",connectionstyle="arc3,rad=-.12",zorder=2))

ax.text(7.2,.72,"The two facts share loan, date, state, branch, product and segment dimensions; only transaction events use the channel dimension.",fontsize=9.2,color="#536a7c",ha="left")
fig.savefig(OUT,bbox_inches="tight",facecolor=fig.get_facecolor())
plt.close(fig)
print(OUT)
