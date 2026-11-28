import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
import db, scraper

px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = px.colors.qualitative.Set2

st.set_page_config(page_title="Application de scraping", layout="wide")

def lire_secret(nom, defaut):
    try:
        return st.secrets[nom]
    except Exception:
        return defaut

KOBO_URL = lire_secret("KOBO_URL", "https://ee.kobotoolbox.org/x/NJF7UjzL")
GFORM_URL = lire_secret("GFORM_URL", "https://docs.google.com/forms/d/e/1FAIpQLSchyUEkQ9SAJYpx7An-KC6v9t1t4USOr4rKARrstbm5wz0Mrw/viewform?usp=header")

st.markdown("""
<style>
h1 { color: #4F46E5; font-weight: 800; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #EEF2FF 0%, #F8FAFC 100%); }
[data-testid="stMetric"] {
    background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px;
    padding: 14px 18px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.stButton > button, .stDownloadButton > button, .stLinkButton > a {
    border-radius: 10px; font-weight: 600;
}
[data-baseweb="tab"] { font-weight: 600; }
</style>
""", unsafe_allow_html=True)

page = st.sidebar.radio("Navigation", ["Scraper", "Download", "Dashboard", "Évaluation"])

# ---------- 1. SCRAPER ----------
if page == "Scraper":
    st.title("Scraper des données (multi-pages)")
    url = st.text_input("URL avec {page}", "https://books.toscrape.com/catalogue/page-{page}.html")
    c1, c2 = st.columns(2)
    p1 = c1.number_input("Page début", 1, 100, 1)
    p2 = c2.number_input("Page fin", 1, 100, 3)
    item = st.text_input("Élément répété", "article.product_pod")
    titre = st.text_input("Titre", "h3 a")
    date = st.text_input("Date (optionnel)", "time")
    lien = st.text_input("Lien", "h3 a")
    if st.button("Lancer le scraping", type="primary"):
        try:
            df = scraper.scrape_pages(url, int(p1), int(p2), item, titre, date, lien)
            now = datetime.now()
            df["annee_collecte"], df["mois_collecte"] = now.year, now.month
            db.save_df(df, "scraping_live", replace=False)
            st.success(f"{len(df)} lignes collectées et enregistrées en base.")
            st.dataframe(df, width="stretch")
        except Exception as e:
            st.error(f"Erreur : {e}")

# ---------- 2. DOWNLOAD : données brutes ----------
elif page == "Download":
    st.title("Données brutes (Web Scraper — non nettoyées)")
    with st.expander("➕ Ajouter des données brutes (CSV)"):
        nom = st.text_input("Nom de la source", "bulletins")
        up = st.file_uploader("CSV brut", type="csv")
        if up and st.button("Enregistrer en base"):
            new = pd.read_csv(up, dtype=str)
            if "annee" not in new.columns:
                now = datetime.now()
                new["annee_collecte"], new["mois_collecte"] = now.year, now.month
            old = db.read_table(f"raw_{nom}")
            data = pd.concat([old, new]).drop_duplicates() if not old.empty else new
            db.save_df(data, f"raw_{nom}")
            st.success(f"{len(new)} lignes ajoutées à raw_{nom} (total : {len(data)}).")
            st.rerun()
    tables = db.list_tables("raw_")
    if not tables:
        st.info("Aucune donnée brute pour le moment.")
    else:
        t = st.selectbox("Source", tables)
        df = db.read_table(t)
        st.dataframe(df, width="stretch")
        st.download_button("Télécharger (CSV)", df.to_csv(index=False).encode("utf-8-sig"), f"{t}.csv", "text/csv")

# ---------- 3. DASHBOARD : données nettoyées ----------
elif page == "Dashboard":
    st.title("Dashboard — données nettoyées")
    tab1, tab2, tab3, tab4 = st.tabs(["Livres", "Voitures", "Motos", "Bulletins météo"])

    with tab1:
        df = db.read_table("clean_books")
        if df.empty:
            st.info("Lancez d'abord : python import_data.py")
        else:
            cats = st.multiselect("Catégorie", sorted(df["category"].unique()))
            if cats:
                df = df[df["category"].isin(cats)]
            a, b, c = st.columns(3)
            a.metric("Livres", len(df))
            b.metric("Prix moyen", f"{df['price'].mean():.2f} £")
            c.metric("Note moyenne", f"{df['rating'].mean():.2f} / 5")
            g1, g2 = st.columns(2)
            g1.plotly_chart(px.histogram(df, x="price", nbins=30, title="Distribution des prix"), width="stretch")
            g2.plotly_chart(px.histogram(df, x="rating", title="Répartition des notes"), width="stretch")
            top = df.groupby("category", as_index=False)["price"].mean().sort_values("price", ascending=False).head(15)
            st.plotly_chart(px.bar(top, x="category", y="price", title="Prix moyen par catégorie (top 15)"), width="stretch")
            st.dataframe(df, width="stretch")

    with tab2:
        df = db.read_table("clean_gaaraas")
        if df.empty:
            st.info("Lancez d'abord : python import_data.py")
        else:
            marques = st.multiselect("Marque", sorted(df["marque"].unique()))
            if marques:
                df = df[df["marque"].isin(marques)]
            a, b, c = st.columns(3)
            a.metric("Annonces", len(df))
            b.metric("Prix moyen", f"{df['prix'].mean():,.0f} FCFA")
            c.metric("Km moyen", f"{df['kilometrage'].mean():,.0f}")
            g1, g2 = st.columns(2)
            m = df.groupby("marque", as_index=False)["prix"].mean().sort_values("prix", ascending=False)
            g1.plotly_chart(px.bar(m, x="marque", y="prix", title="Prix moyen par marque"), width="stretch")
            g2.plotly_chart(px.pie(df, names="boite", title="Boîte de vitesse"), width="stretch")
            st.plotly_chart(px.scatter(df, x="annee", y="prix", color="marque", title="Prix selon l'année du véhicule"), width="stretch")
            st.dataframe(df, width="stretch")

    with tab3:
        df = db.read_table("clean_motos")
        if df.empty:
            st.info("Lancez d'abord : python import_data.py")
        else:
            st.metric("Annonces", len(df))
            if df["prix"].isna().all():
                st.warning("Les prix des motos sont tous manquants dans la source.")
            n = df.groupby("marque", as_index=False).size()
            st.plotly_chart(px.bar(n, x="marque", y="size", title="Annonces par marque"), width="stretch")
            st.plotly_chart(px.histogram(df, x="annee", title="Année des motos"), width="stretch")
            st.dataframe(df, width="stretch")

    with tab4:
        df = db.read_table("clean_bulletins")
        if df.empty:
            st.info("Lancez d'abord : python import_data.py")
        else:
            f1, f2, f3 = st.columns(3)
            ordre = df.sort_values("mois_num")["mois"].unique().tolist()
            ans = f1.multiselect("Année", sorted(df["annee"].unique()))
            mois = f2.multiselect("Mois", ordre)
            sts = f3.multiselect("Station", sorted(df["station"].unique()))
            if ans:
                df = df[df["annee"].isin(ans)]
            if mois:
                df = df[df["mois"].isin(mois)]
            if sts:
                df = df[df["station"].isin(sts)]
            a, b, c, d = st.columns(4)
            a.metric("Stations", df["station"].nunique())
            b.metric("Tmax record", f"{df['Tmax_maxmax'].max():.1f} °C")
            c.metric("Tmin record", f"{df['Tmin_minmin'].min():.1f} °C")
            d.metric("Tmax moyenne", f"{df['Tmax_maxmax'].mean():.1f} °C")
            t = df.groupby(["annee", "mois_num", "mois"], as_index=False)[["Tmax_maxmax", "Tmin_minmin"]].mean()
            t["periode"] = t["annee"].astype(str) + "-" + t["mois_num"].astype(str).str.zfill(2)
            t = t.sort_values("periode")
            st.plotly_chart(px.line(t, x="periode", y=["Tmax_maxmax", "Tmin_minmin"], markers=True,
                                    title="Évolution mensuelle des températures (moyenne des stations)"), width="stretch")
            g1, g2 = st.columns(2)
            s_ = df.groupby("station", as_index=False)["Tmax_maxmax"].mean().sort_values("Tmax_maxmax", ascending=False)
            g1.plotly_chart(px.bar(s_, x="station", y="Tmax_maxmax", title="Tmax moyenne par station"), width="stretch")
            g2.plotly_chart(px.box(df, x="mois", y="Tmax_maxmax", color="annee", title="Distribution de Tmax par mois"), width="stretch")
            st.dataframe(df, width="stretch")

# ---------- 4. ÉVALUATION ----------
else:
    st.title("Évaluation de l'application")
    st.link_button("Ouvrir le formulaire Kobo", KOBO_URL)
    st.link_button("Ouvrir le formulaire Google Forms", GFORM_URL)