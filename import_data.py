import glob, os
import pandas as pd
from datetime import datetime
import db

now = datetime.now()

def ajouter_date(df):
    df["annee_collecte"] = now.year
    df["mois_collecte"] = now.month
    return df

def trouver(motif):
    """Cherche un fichier dans le dossier courant, data, le dossier parent et Téléchargements."""
    dossiers = [".", "data", "..", os.path.join(os.path.expanduser("~"), "Downloads")]
    for d in dossiers:
        trouves = glob.glob(os.path.join(d, motif))
        if trouves:
            return trouves[0]
    return None

# ---------- Préparation des bulletins (ajoute annee et mois au fichier nettoyé) ----------
def preparer_bulletins():
    if os.path.exists("data/bulletins_clean.csv") and os.path.exists("data/bulletins_brut.csv"):
        return True
    f_brut = trouver("concatenation_brute*.csv")
    f_clean = trouver("data_clean*.csv")
    if not f_brut or not f_clean:
        print("!! Bulletins ignorés : copiez concatenation_brute.csv et data_clean.csv dans le dossier streamlit_app.")
        return False
    NUM = ["Tmax_maxmax", "Tmax_minmax", "Tmin_maxmin", "Tmin_minmin"]
    NOMS = {"Kedougou": "Kédougou", "Tamba": "Tambacounda", "Thies": "Thiès",
            "Stlouis": "Saint Louis", "Linguere": "Linguère", "Ranerou": "Ranérou"}
    MOIS = {"janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
            "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12}
    brut = pd.read_csv(f_brut)
    propre = pd.read_csv(f_clean)
    b = brut.copy()
    for k in NUM:
        b[k] = pd.to_numeric(b[k].astype(str).str.replace(",", ".").str.strip(), errors="coerce")
    b["station"] = b["station"].replace(NOMS)
    b = b[~b[NUM].isna().all(axis=1)].reset_index(drop=True)
    if len(b) != len(propre) or not (b["station"].values == propre["station"].values).all():
        print("!! Bulletins ignorés : les deux fichiers ne correspondent pas.")
        return False
    out = propre.copy()
    out.insert(0, "annee", b["annee"].values)
    out.insert(1, "mois", b["mois"].values)
    out.insert(2, "mois_num", out["mois"].map(MOIS))
    out.to_csv("data/bulletins_clean.csv", index=False)
    brut.to_csv("data/bulletins_brut.csv", index=False)
    print(f"Bulletins préparés depuis {f_brut} et {f_clean}")
    return True

bulletins_ok = preparer_bulletins()

# ---------- Données nettoyées ----------
CLEAN = {
    "clean_books":   "data/books_clean.csv",
    "clean_gaaraas": "data/gaaraas_clean.csv",
    "clean_motos":   "data/motos_clean.csv",
}
if bulletins_ok:
    CLEAN["clean_bulletins"] = "data/bulletins_clean.csv"

for table, path in CLEAN.items():
    df = pd.read_csv(path).drop_duplicates()
    if table == "clean_books":
        df = df.drop(columns=["desc"], errors="ignore")
    if table != "clean_bulletins":
        df = ajouter_date(df)
    db.save_df(df, table)
    print(f"{table} : {len(df)} lignes")

# ---------- Données brutes ----------
RAW = {
    "raw_auto":  "data/raw_auto.xlsx",
    "raw_books": "data/raw_books.xlsx",
    "raw_motos": "data/raw_motos.xlsx",
}
if bulletins_ok:
    RAW["raw_bulletins"] = "data/bulletins_brut.csv"

for table, path in RAW.items():
    df = pd.read_csv(path, dtype=str) if path.endswith(".csv") else pd.read_excel(path)
    if table != "raw_bulletins":
        df = ajouter_date(df)
    db.save_df(df, table)
    print(f"{table} : {len(df)} lignes")