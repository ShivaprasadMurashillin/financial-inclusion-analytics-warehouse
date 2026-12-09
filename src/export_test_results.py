"""Convert pytest JUnit XML into compact CSV/JSON evidence."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def main():
    root=ET.parse(ROOT/'outputs/test_results.xml').getroot(); cases=root.findall('.//testcase'); rows=[]
    for c in cases:
        failed=c.find('failure') is not None or c.find('error') is not None
        rows.append({'test_id':c.attrib.get('name',''),'name':c.attrib.get('name','').replace('_',' '),
            'layer':'raw anomaly' if 'raw' in c.attrib.get('name','') or 'seeded' in c.attrib.get('name','') else 'warehouse/KPI',
            'status':'FAIL' if failed else 'PASS','duration_seconds':float(c.attrib.get('time',0)),
            'detail':(c.findtext('failure') or c.findtext('error') or '').strip()})
    pd.DataFrame(rows).to_csv(ROOT/'outputs/test_results.csv',index=False)
    (ROOT/'outputs/test_results.json').write_text(json.dumps({'summary':{'total':len(rows),'passed':sum(r['status']=='PASS' for r in rows),'failed':sum(r['status']=='FAIL' for r in rows)},'tests':rows},indent=2),encoding='utf-8')
    print(f"exported {len(rows)} tests; passed={sum(r['status']=='PASS' for r in rows)}; failed={sum(r['status']=='FAIL' for r in rows)}")
if __name__=='__main__': main()
