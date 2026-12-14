import sqlite3, pandas as pd
from pathlib import Path

RAW = Path("data/raw")
DB = Path("data/olist.db")
conn = sqlite3.connect(DB)

for csv in RAW.glob("*.csv"):
    name = csv.stem.replace("olist_", "").replace("_dataset", "")
    df = pd.read_csv(csv)
    df.to_sql(name, conn, if_exists="replace", index=False)
    print(f"{name}: {len(df):,} rows")

conn.close()
print("Done ->", DB)