"""Load raw CSVs and build a repeatable SQLite star-schema warehouse."""
from pathlib import Path
import os
import sqlite3, time, subprocess, sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; DB=ROOT/'outputs/warehouse_full.sqlite'; BUILD_DB=ROOT/'outputs/warehouse_full.building.sqlite'
def main():
    t=time.time(); DB.parent.mkdir(exist_ok=True)
    # Build beside the published database, then replace it atomically. An open
    # dashboard keeps reading the last complete warehouse during the rebuild.
    if BUILD_DB.exists(): BUILD_DB.unlink()
    con=sqlite3.connect(BUILD_DB,timeout=120)
    try:
        con.execute('PRAGMA journal_mode=DELETE')
        # Profiling independently discovers row-level DPD discrepancies before ETL.
        subprocess.run([sys.executable,str(ROOT/'src/profile_raw.py')],check=True)
        for name in ['loans','loan_installments','payments','loan_monthly']:
            df=pd.read_csv(ROOT/'data/raw'/f'{name}.csv')
            df.to_sql('raw_'+name,con,if_exists='replace',index=False,chunksize=50000)
        pd.read_csv(ROOT/'outputs/dpd_discrepancies.csv').to_sql('qa_stale_dpd',con,if_exists='replace',index=False)
        sql=(ROOT/'sql/warehouse.sql').read_text(); con.executescript(sql)
        con.execute('CREATE TABLE IF NOT EXISTS qa_run_log (completed_at TEXT, elapsed_seconds REAL)')
        con.execute('INSERT INTO qa_run_log VALUES (datetime(\'now\'),?)',(time.time()-t,)); con.commit()
    finally:
        con.close()
    os.replace(BUILD_DB,DB)
    print(f'Warehouse atomically published at {DB} in {time.time()-t:.1f}s')
if __name__=='__main__': main()
