"""Compare independent raw findings with the generated seed register."""
from pathlib import Path
import json, pandas as pd
R=Path(__file__).resolve().parents[1]; findings=pd.read_csv(R/'outputs/profiling_findings.csv'); manifest=json.loads((R/'seed_manifest.json').read_text())['issues']
mapping={'D01':'duplicate loan_id','D02':'duplicate transaction_id','D03':'empty branch-month feed BR0101 2025-06','D04':'non-INR unit values','D05':'orphan loan references','D06':'stale reported DPD'}
rows=[]
for issue in manifest:
    hit=findings[findings.issue==mapping[issue['id']]]
    rows.append({'seed_id':issue['id'],'seeded_rows':issue['rows'],'profiling_finding':mapping[issue['id']],'profile_detected':bool(len(hit) and (issue['id']=='D06' or int(hit.iloc[0]['count'])>0)),'handling':issue['treatment']})
pd.DataFrame(rows).to_csv(R/'outputs/seed_comparison.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False))
