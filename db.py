import os, sqlite3
import pandas as pd

DB_PATH = "data/app.db"
os.makedirs("data", exist_ok=True)

def conn():
    return sqlite3.connect(DB_PATH)

def save_df(df, table, replace=True):
    with conn() as c:
        df.to_sql(table, c, if_exists="replace" if replace else "append", index=False)

def read_table(table):
    with conn() as c:
        try:
            return pd.read_sql(f"SELECT * FROM {table}", c)
        except Exception:
            return pd.DataFrame()

def list_tables(prefix=""):
    with conn() as c:
        rows = c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE ?", (prefix + "%",)).fetchall()
    return [r[0] for r in rows]
