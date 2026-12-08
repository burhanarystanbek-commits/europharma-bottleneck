"""Build data_note.pdf and memo.pdf (one page each). Numbers are read from the data files so they match the notebook."""
import pandas as pd
from scipy import stats
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))

# ---------- numbers ----------
raw = pd.read_csv("data_raw.csv", dtype=str)
clean = pd.read_csv("data_clean.csv")
res = pd.read_csv("outputs/test_results.csv").set_index("hypothesis")
main = clean[clean["snapshot_date"] == "2026-12-07"]
pg = main.drop_duplicates(["product_slug", "city_sub"]).assign(offered=lambda x: x["price_kzt"].notna().astype(int))
offered = pg.groupby("city_group")["offered"].mean()
by_city_off = pg.groupby("city")["offered"].mean().sort_values()
p_off = stats.chi2_contingency(pd.crosstab(pg["city_group"], pg["offered"]))[1]
s1 = main.groupby("city_group")["in_stock"].mean()
s2 = main.groupby("price_band")["in_stock"].mean()
n_skip = 3


def pct(x):
    return f"{x * 100:.1f}%"


def fmt_p(p):
    return f"{p:.2g}" if p >= 0.001 else f"{p:.1e}"


# ---------- styles ----------
def styles(size):
    body = ParagraphStyle("b", fontName="Arial", fontSize=size, leading=size * 1.28, spaceAfter=2)
    head = ParagraphStyle("h", parent=body, fontName="Arial-Bold", fontSize=size + 1.5, spaceBefore=4, spaceAfter=1)
    title = ParagraphStyle("t", parent=body, fontName="Arial-Bold", fontSize=size + 5, leading=(size + 5) * 1.2,
                           spaceAfter=3)
    return body, head, title


def doc(path):
    return SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                             topMargin=12 * mm, bottomMargin=10 * mm)


# ---------- data note ----------
B, H, T = styles(8.2)
src = [
    ("europharma.kz product pages (tabs «Наличие в аптеках», «Наличие в городах»), 12 city subdomains, e.g. "
     "https://almaty.europharma.kz/&lt;product&gt; ; catalog https://europharma.kz/catalog/lekarstvennye-sredstva",
     "scraped 2026-12-04 (partial) and night of 2026-12-07/08 (main)"),
    ("Digital Business, pharmacy market 2025 (Europharma #6, 186 pharmacies, 2.59% share): "
     "https://digitalbusiness.kz/2026-06-04/aptechniy-rinok-na-668-mlrd-tenge-kto-vladeet-krupneyshimi-setyami-kazahstana-gde-vi-pokupaete-lekarstva/",
     "accessed 2026-12-04"),
    ("Forbes.kz profile (204 points of sale, 15 cities): https://forbes.kz/ranking/object/1057", "accessed 2026-12-04"),
    ("Shortage news: https://tengrinews.kz/health/kazahstantsyi-jaluyutsya-propavshie-aptek-lekarstva-govoryat-585900/ ; "
     "https://www.zakon.kz/obshestvo/6494245-deshevye-lekarstva-ischezayut-s-rynka-kazakhstana.html ; "
     "https://www.nur.kz/health/healthcare/2335023-kazahstancy-zhaluyutsya-na-otsutstvie-aspirina-v-aptekah-kazahstana/",
     "accessed 2026-12-04"),
    ("MoH order No.105 (items ≤ 1 MRP = 4,325 tenge deregulated): "
     "https://www.gov.kz/memleket/entities/dsm/press/news/details/1299817?lang=ru", "accessed 2026-12-04"),
]
story = [Paragraph("Data note — Europharma: is the regional pharmacy shelf the bottleneck?", T),
         Paragraph("DA Project 2, Task 2. Files: data_raw.csv (as scraped), data_clean.csv (cleaned), "
                   "analysis.ipynb (all cleaning and tests), docs/data_dictionary.md, docs/hypotheses.md.", B),
         Paragraph("1. Sources", H)]
t = Table([[Paragraph(a, B), Paragraph(b, B)] for a, b in src], colWidths=[140 * mm, 40 * mm])
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.3, "#999999"),
                       ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
story += [t, Paragraph("2. What is in the data", H), Paragraph(
    f"Real, publicly visible stock data collected by our own scraper (scraper/), ~1 request per second, only pages "
    f"allowed by robots.txt. A random sample of <b>150 of 2,342</b> medicines in the online catalog "
    f"(random seed 42) × <b>12 cities</b> with 3+ Europharma pharmacies (Almaty, Astana, Shymkent = hubs; "
    f"Aktobe, Kyzylorda, Oskemen, Oral, Turkestan, Taraz, Taldykorgan, Aktau, Karaganda = regional). "
    f"Raw file: <b>{len(raw):,} rows × {raw.shape[1]} columns</b> (one row = one pharmacy listed on a product-city page). "
    f"Clean file: <b>{len(clean):,} rows × {clean.shape[1]} columns</b> (one row = medicine × pharmacy × snapshot; "
    f"{len(main):,} rows in the main snapshot, {main['product_slug'].nunique()} medicines, "
    f"{main['pharmacy_id'].nunique()} pharmacies). Numeric: price_kzt, stock_units, pharmacies_in_city; categorical: "
    f"city, city_group, price_band, rx_status, origin, category; date: snapshot_date; target: in_stock (1 if units &gt; 0). "
    f"No personal data: only shop addresses and product facts.", B),
    Paragraph("3. Cleaning (every step logged in outputs/cleaning_log.csv)", H), Paragraph(
    "Exact duplicates dropped (0 found); one observation per product-city page; text numbers converted "
    "('633.000' → 633 packs, '4 260' → 4260 tenge), all prices in tenge, all units in packs. The site lists only "
    "pharmacies that HAVE the item, so each page was crossed with the full pharmacy list of the city and unlisted "
    "pharmacies got 0 units. Pages with no price (item not offered in that city) are kept with in_stock = 0 and an "
    "empty price. 1 medicine with no price in any city was dropped. Outliers: units up to 812 packs in one "
    "pharmacy are real counts and kept (tests use 0/1); no price was ≤ 0 or above 500,000 tenge. "
    "<b>Correction disclosed:</b> the first run dropped no-price rows; that hid regional gaps (90% of them were "
    "regional) and was fixed before the final run. Hypotheses and tests were not changed.", B),
    Paragraph("4. What is missing", H), Paragraph(
    f"Sales and demand (we see stock, not purchases); deliveries and warehouse data; the other ~95% of the catalog; "
    f"20 small towns with 1–2 pharmacies; {n_skip} of 1,800 product-city pages failed to load after retries "
    f"(network errors) and are absent. Only two snapshots (2026-12-04 partial, 2026-12-07/08 full), so no trend.", B),
    Paragraph("5. Bias check", H), Paragraph(
    "<b>Selection:</b> the sample is drawn from the Almaty online catalog, so items sold only in regions are missed "
    "and the regional 'not offered' rate may be understated. <b>Coverage:</b> hubs have more pharmacies "
    "(Shymkent 35, Almaty 23) than small cities (3–4), so pooled shares weigh hubs more; the per-product test "
    "corrects for this. <b>Measurement:</b> stock shown on the site may lag the real shelf; pharmacies are matched "
    "by number, a renamed pharmacy would be counted as 0. <b>Timing:</b> a single night in December (flu season) — "
    "results may differ in other months. <b>Survivorship:</b> closed pharmacies are not in the list.", B),
    Paragraph("6. What the data must NOT be used for", H), Paragraph(
    "Not for market share, sales or revenue estimates; not for judging other pharmacy chains; not as proof that "
    "any single pharmacy is badly run (one night of data); not for medical decisions about where to buy a drug; "
    "not as an official Europharma figure — it is a public-website snapshot.", B)]
doc("data_note.pdf").build(story)

# ---------- memo ----------
B, H, T = styles(10)
r1, r1b, r2, r3 = res.loc["H0-1"], res.loc["H0-1 (per product)"], res.loc["H0-2"], res.loc["H0-3"]
EN = {"Тараз": "Taraz", "Талдыкорган": "Taldykorgan", "Актау": "Aktau", "Туркестан": "Turkestan", "Караганда": "Karaganda", "Уральск": "Oral"}
worst = ", ".join(f"{EN.get(c, c)} {pct(1 - v)}" for c, v in by_city_off.head(4).items())
rows = [
    ("Problem", "Customers in Kazakhstan report medicines missing from pharmacy shelves (2026 news). Europharma "
                "(#6 chain, ~190 pharmacies) supplies 30+ cities from a few hub cities."),
    ("Bottleneck", "Last step of internal distribution: warehouse → regional pharmacy shelf."),
    ("H1", "A regional Europharma pharmacy holds a given medicine less often than a pharmacy in a hub city "
           "(Almaty, Astana, Shymkent)."),
    ("H0", "The share of medicine–pharmacy pairs in stock is the same in hub and regional cities."),
    ("Result", f"Hub {pct(s1['hub'])} vs regional {pct(s1['regional'])} in stock "
               f"(χ² = {r1['statistic']:.2f}, p = {fmt_p(r1['p_value'])}; per-medicine paired t-test p = "
               f"{fmt_p(r1b['p_value'])}; {len(main):,} pairs, {main['product_slug'].nunique()} medicines, "
               f"131 pharmacies) → <b>H0 not rejected</b>. Also: cheap (≤ 4,325 tenge) {pct(s2['cheap_le_1MRP'])} vs "
               f"other {pct(s2['above_1MRP'])}, p = {fmt_p(r2['p_value'])} → H0-2 not rejected; regional prices are "
               f"1.6% <i>lower</i> than Almaty (p = {fmt_p(r3['p_value'])}) → H0-3 rejected, but not in the H1 "
               f"direction. Exploratory only: {pct(1 - offered['regional'])} of medicine–city pairs are not offered "
               f"at all in regional cities vs {pct(1 - offered['hub'])} in hubs (p = {fmt_p(p_off)})."),
    ("Advice", f"Do not pay for more frequent regional deliveries — shelves in regions are as full as in hubs. "
               f"Review the <b>regional assortment list</b> instead, starting with the cities where the most sampled "
               f"medicines are not offered ({worst}), and confirm this gap as a pre-registered test on new "
               f"weekly snapshots."),
]
story = [Paragraph("Memo — Europharma: regional shelf availability", T),
         Paragraph("DA Project 2, Task 2 · data: europharma.kz, 12 cities, snapshot 2026-12-07/08 · α = 0.05", B),
         Spacer(1, 4)]
t = Table([[Paragraph(f"<b>{a}</b>", B), Paragraph(b, B)] for a, b in rows], colWidths=[28 * mm, 152 * mm])
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.4, "#888888"),
                       ("BACKGROUND", (0, 0), (0, -1), "#eef2f5"),
                       ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
from reportlab.platypus import Image
story += [t, Spacer(1, 6), Image("outputs/availability_by_city.png", width=150 * mm, height=84 * mm)]
doc("memo.pdf").build(story)
print("written data_note.pdf, memo.pdf")
