"""Scraping multi-pages (requests + BeautifulSoup)."""
import time, requests, pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; StreamlitScraper/1.0)"}

def add_year_month(df, col="date_publication"):
    """Ajoute les variables Année et Mois (bulletins)."""
    d = pd.to_datetime(df[col], errors="coerce", dayfirst=True)
    df["annee"], df["mois"] = d.dt.year, d.dt.month
    return df

def scrape_pages(url_tpl, first, last, item_sel, title_sel, date_sel, link_sel, delay=1.0, progress=None):
    """url_tpl contient {page}, ex: https://site.com/bulletins?page={page}"""
    rows = []
    for p in range(first, last + 1):
        r = requests.get(url_tpl.format(page=p), headers=HEADERS, timeout=20)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        for it in soup.select(item_sel):
            t, d, l = it.select_one(title_sel), it.select_one(date_sel), it.select_one(link_sel)
            rows.append({
                "page": p,
                "titre": t.get_text(strip=True) if t else None,
                "date_publication": d.get_text(strip=True) if d else None,
                "lien": urljoin(url_tpl, l["href"]) if l and l.get("href") else None,
            })
        if progress: progress((p - first + 1) / (last - first + 1))
        time.sleep(delay)
    return add_year_month(pd.DataFrame(rows))
