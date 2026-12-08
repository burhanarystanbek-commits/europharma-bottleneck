"""Builds analysis.ipynb (cleaning + hypothesis tests) and runs it.

Usage: python make_notebook.py
"""
import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

cells = []


def md(s):
    cells.append(nbf.v4.new_markdown_cell(s.strip()))


def code(s):
    cells.append(nbf.v4.new_code_cell(s.strip()))


md("""
# Europharma: where do medicines go missing?

**Problem.** Medicines go missing from Kazakh pharmacy shelves in 2026 (Tengrinews, Zakon.kz, NUR.KZ),
and medicines up to 4,325 ₸ left state price regulation on 2026-09-04.
Europharma (#6 chain, ~2.6% of the 667.7 bln ₸ retail market) serves 140+ pharmacies in 30+ cities.

**Suspected bottleneck.** The warehouse → regional pharmacy step: stock may sit in the hub cities while
regional shelves are empty.

**Data.** Real, scraped from europharma.kz product pages: units of each sampled medicine in each pharmacy
of 12 cities, plus the price in each city. See `data_note.pdf` and `docs/hypotheses.md`
(hypotheses written before the analysis).

This notebook turns `data_raw.csv` into `data_clean.csv` and runs the three pre-registered tests.
Anyone who runs it on the same raw files gets the same clean file.
""")

code("""
import json, re
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAW_PH = "data_raw.csv"
RAW_CITY = "data_raw_city_prices.csv"
PHARMACY_LIST = "scraper/cities_pharmacies.json"
MAIN_SNAPSHOT = "2026-12-07"      # the only complete snapshot; used for the tests
HUBS = {"almaty", "ast", "shymkent"}
MRP_2026 = 4325                   # 1 MRP in 2026, the deregulation threshold (tenge)
ALPHA = 0.05

raw = pd.read_csv(RAW_PH, dtype=str, keep_default_na=False)
print(raw.shape)
raw.head(3)
""")

md("## 1. Cleaning, step by step")

code("""
log = []   # every cleaning step and how many rows it touched
def step(name, before, after, why):
    log.append({"step": name, "rows_before": before, "rows_after": after, "why": why})

# 1.1 exact duplicate rows (the scraper is resumable, a crash could write a pair twice)
n0 = len(raw)
raw = raw.drop_duplicates()
step("drop exact duplicates", n0, len(raw), "same row written twice")

# 1.2 one product-city page must count once per snapshot: if a pair was scraped twice, keep the first scrape
first = raw.groupby(["snapshot_date", "product_slug", "city_sub"])["scraped_at"].transform("min")
n0 = len(raw)
raw = raw[raw["scraped_at"] == first]
step("keep first scrape of each product-city page", n0, len(raw), "a page is one observation")

# 1.3 pages without a product name = removed/404 product: not a stock-out, the item does not exist
n0 = len(raw)
missing_name = raw["product_name"].str.strip() == ""
raw = raw[~missing_name]
step("drop pages with no product", n0, len(raw), "page did not show a product")

# 1.4 types: units '633.000' -> 633 ; price '4 260' -> 4260
def to_num(s):
    s = str(s).replace("\\xa0", "").replace(" ", "").replace("₸", "").replace(",", ".")
    return pd.to_numeric(s, errors="coerce")

raw["stock_units"] = raw["stock_units_raw"].map(to_num)
raw["price_kzt"] = raw["price_page_raw"].map(to_num)
raw["snapshot_date"] = pd.to_datetime(raw["snapshot_date"])
raw["scraped_at"] = pd.to_datetime(raw["scraped_at"])
print(raw[["stock_units", "price_kzt"]].describe())
""")

md("""
### 1.5 From "pharmacies that hold the item" to a full grid

A product page lists only pharmacies that **have** the item. A pharmacy that is missing from the list
holds **0 units**. So for every product-city page we cross the product with all pharmacies of that city
(the city's pharmacy list from `/map`, plus any pharmacy seen on product pages of that city), and set
units = 0 where the pharmacy was not listed. Pharmacies are matched by their number ("Аптека №57").
""")

code("""
def ph_no(title):
    m = re.search(r"(?:№|Аптека)\\s*(\\d+)", str(title))
    return m.group(1) if m else None

cities = json.load(open(PHARMACY_LIST, encoding="utf-8"))
city_name = {k: v["name"] for k, v in cities.items()}
universe = {(sub, ph_no(p["title"])): p["address"] for sub, v in cities.items() for p in v["pharmacies"]}

listed = raw[raw["pharmacy_title"] != ""].copy()
listed["pharmacy_no"] = listed["pharmacy_title"].map(ph_no)
for _, r in listed.drop_duplicates(["city_sub", "pharmacy_no"]).iterrows():
    universe.setdefault((r["city_sub"], r["pharmacy_no"]), r["pharmacy_address"])
uni = pd.DataFrame([{"city_sub": c, "pharmacy_no": n, "pharmacy_address": a} for (c, n), a in universe.items()])

pages_cols = ["snapshot_date", "scraped_at", "city_sub", "product_slug", "product_id", "product_name", "price_kzt",
              "prescription_status", "country", "manufacturer", "breadcrumbs"]
pages = raw[pages_cols].drop_duplicates(["snapshot_date", "product_slug", "city_sub"])
grid = pages.merge(uni[uni["city_sub"].isin(pages["city_sub"].unique())], on="city_sub", how="left")
units = (listed.groupby(["snapshot_date", "product_slug", "city_sub", "pharmacy_no"], as_index=False)
               .agg(stock_units=("stock_units", "max"), stock_badge=("stock_badge", "first")))
df = grid.merge(units, on=["snapshot_date", "product_slug", "city_sub", "pharmacy_no"], how="left")
df["stock_units"] = df["stock_units"].fillna(0)
df["stock_badge"] = df["stock_badge"].fillna("none")
step("expand to product x pharmacy grid", len(raw), len(df), "unlisted pharmacy = 0 units")
print(df.shape)
""")

code("""
# 1.6 derived columns
df["city"] = df["city_sub"].map(city_name)
df["city_group"] = np.where(df["city_sub"].isin(HUBS), "hub", "regional")
df["in_stock"] = (df["stock_units"] > 0).astype(int)                 # target column for H0-1 and H0-2
# price band is a property of the PRODUCT: its Almaty price (the reference catalog),
# or the median of its city prices if Almaty has none
ref = df.drop_duplicates(["snapshot_date", "product_slug", "city_sub"])
ref_price = (ref[ref["city_sub"] == "almaty"].groupby(["snapshot_date", "product_slug"])["price_kzt"].first()
             .combine_first(ref.groupby(["snapshot_date", "product_slug"])["price_kzt"].median()))
df["ref_price"] = df.set_index(["snapshot_date", "product_slug"]).index.map(ref_price)
df["price_band"] = np.where(df["ref_price"] <= MRP_2026, "cheap_le_1MRP", "above_1MRP")
df.loc[df["ref_price"].isna(), "price_band"] = "unknown"
df["rx_status"] = df["prescription_status"].str.rsplit("/", n=1).str[-1].replace({"": "unknown"})
df["category"] = df["breadcrumbs"].str.split(" > ").str[3].fillna("unknown")
df["origin"] = np.where(df["country"].str.strip().str.lower() == "казахстан", "domestic", "imported")
df.loc[df["country"].str.strip() == "", "origin"] = "unknown"
df["pharmacies_in_city"] = df.groupby(["snapshot_date", "product_slug", "city_sub"])["pharmacy_no"].transform("count")
df["pharmacy_id"] = df["city_sub"] + "-" + df["pharmacy_no"].astype(str)

# 1.7 missing values
print(df.isna().sum()[df.isna().sum() > 0])
# A page with no price (and almost always no pharmacies, no availability flag) means the item is
# NOT OFFERED in that city. These pages sit mostly in regional cities, so dropping them would make
# regions look better. They are KEPT: in_stock stays as observed (0), price_kzt stays empty.
no_price = df["price_kzt"].isna()
print("rows on pages without a price (item not offered in the city):", no_price.sum(),
      "| of them in stock:", df.loc[no_price, "in_stock"].sum())
step("keep rows with no price (item not offered in city)", len(df), len(df),
     "price left empty; row still counts for H0-1/H0-2, skipped in H0-3")
n0 = len(df)
df = df[df["price_band"] != "unknown"]
step("drop products with no price in any city", n0, len(df), "cannot be put in a price band")
""")

code("""
# 1.8 outliers: very large units in one pharmacy. They are real counts shown by the site
# (e.g. a central pharmacy stocking 700+ boxes), so they are KEPT; tests use in_stock (0/1) and prices,
# so extreme units cannot drive the result.
q = df.loc[df["stock_units"] > 0, "stock_units"].quantile([0.5, 0.99, 1.0])
print(q)
print("rows with units > 99th pct:", (df["stock_units"] > q.loc[0.99]).sum())
# price sanity: 0 or above 500,000 tenge would be an error
bad_price = (df["price_kzt"] <= 0) | (df["price_kzt"] > 500_000)
print("impossible prices:", bad_price.sum())
bad_price = bad_price.fillna(False)
n0 = len(df); df = df[~bad_price]; step("drop impossible prices", n0, len(df), "price <= 0 or > 500,000 ₸")
""")

code("""
clean_cols = ["snapshot_date", "scraped_at", "city", "city_sub", "city_group", "pharmacy_id", "pharmacy_no",
              "product_id", "product_slug", "product_name", "category", "rx_status", "origin", "manufacturer",
              "price_kzt", "price_band", "pharmacies_in_city", "stock_units", "stock_badge", "in_stock"]
clean = df[clean_cols].sort_values(["snapshot_date", "product_slug", "city_sub", "pharmacy_no"]).reset_index(drop=True)
assert not clean.duplicated(["snapshot_date", "product_slug", "pharmacy_id"]).any()
clean.to_csv("data_clean.csv", index=False, encoding="utf-8")
pd.DataFrame(log).to_csv("outputs/cleaning_log.csv", index=False)
print(clean.shape)
print(clean.groupby("snapshot_date").agg(rows=("in_stock", "size"), products=("product_slug", "nunique"),
                                         pharmacies=("pharmacy_id", "nunique"), cities=("city", "nunique")))
pd.DataFrame(log)
""")

md("## 2. A first look (descriptive, not a test)")

code("""
main = clean[clean["snapshot_date"] == MAIN_SNAPSHOT].copy()
by_city = (main.groupby(["city", "city_group"])
               .agg(pharmacies=("pharmacy_id", "nunique"), in_stock_share=("in_stock", "mean"))
               .sort_values("in_stock_share"))
print(by_city.round(3))
fig, ax = plt.subplots(figsize=(8, 4.5))
colors = by_city.index.get_level_values("city_group").map({"hub": "#2a6f97", "regional": "#c8553d"})
ax.barh(by_city.index.get_level_values("city"), by_city["in_stock_share"] * 100, color=colors)
ax.set_xlabel("% of product-pharmacy pairs in stock"); ax.set_title(f"Availability by city, {MAIN_SNAPSHOT} (blue = hub)")
plt.tight_layout(); plt.savefig("outputs/availability_by_city.png", dpi=150); plt.show()
""")

md("## 3. Hypothesis tests (pre-registered in docs/hypotheses.md)")

code("""
results = []
def report(name, h0, test, stat, p, effect):
    decision = "H0 rejected" if p < ALPHA else "H0 not rejected"
    results.append({"hypothesis": name, "H0": h0, "test": test, "statistic": round(stat, 3),
                    "p_value": p, "effect": effect, "decision": decision})
    print(f"{name}: {test} = {stat:.3f}, p = {p:.3g} -> {decision}. {effect}")

# H0-1: in-stock share is the same in hub and regional cities
t1 = pd.crosstab(main["city_group"], main["in_stock"])
chi2, p1, dof, _ = stats.chi2_contingency(t1)
s = main.groupby("city_group")["in_stock"].mean()
report("H0-1", "in-stock share hub = regional", "chi-square", chi2, p1,
       f"hub {s['hub']:.1%} vs regional {s['regional']:.1%} ({(s['regional']-s['hub'])*100:+.1f} p.p.)")
t1
""")

code("""
# H0-1 robustness: pairs inside one product are not independent, so compare per product
per_prod = main.pivot_table(index="product_slug", columns="city_group", values="in_stock", aggfunc="mean").dropna()
t, p1b = stats.ttest_rel(per_prod["regional"], per_prod["hub"])
d = (per_prod["regional"] - per_prod["hub"])
report("H0-1 (per product)", "mean of (regional share - hub share) = 0", "paired t-test", t, p1b,
       f"mean difference {d.mean()*100:+.1f} p.p. over {len(d)} products")
""")

code("""
# H0-2: in-stock share is the same for cheap (<= 1 MRP) and other medicines
t2 = pd.crosstab(main["price_band"], main["in_stock"])
chi2, p2, _, _ = stats.chi2_contingency(t2)
s = main.groupby("price_band")["in_stock"].mean()
report("H0-2", "in-stock share cheap = above 1 MRP", "chi-square", chi2, p2,
       f"cheap {s.get('cheap_le_1MRP', np.nan):.1%} vs above {s.get('above_1MRP', np.nan):.1%}")
t2
""")

code("""
# H0-3: the same product costs the same in regional cities as in Almaty
prices = main.drop_duplicates(["product_slug", "city_sub"])[["product_slug", "city_sub", "city_group", "price_kzt"]]
alm = prices[prices["city_sub"] == "almaty"].set_index("product_slug")["price_kzt"]
reg = prices[prices["city_group"] == "regional"].groupby("product_slug")["price_kzt"].mean()
pair = pd.concat({"almaty": alm, "regional": reg}, axis=1).dropna()
t, p3 = stats.ttest_rel(pair["regional"], pair["almaty"])
diff = pair["regional"] - pair["almaty"]
report("H0-3", "mean(regional price - Almaty price) = 0", "paired t-test", t, p3,
       f"regional is {diff.mean():+.0f} ₸ on average ({(diff/pair['almaty']).mean():+.1%}), {len(pair)} products")
""")

code("""
res = pd.DataFrame(results)
res.to_csv("outputs/test_results.csv", index=False)
res
""")

md("""
**Note on a cleaning correction (made before the final run, reported for honesty).** The first run of this
notebook dropped rows whose page had no price (2,318 rows). On inspection those pages mean "item not offered
in this city", and 90% of them were in regional cities, so dropping them hid regional gaps and produced
hub 58.4% vs regional 67.8% (H0-1 rejected in the *opposite* direction of H1). The rule was corrected to keep
those rows as in_stock = 0. The hypotheses, tests and α were not changed. Results above are after the correction.

## 4. Exploratory (not pre-registered, not used as evidence)
""")

code("""
# E1: is the item offered at all in the city (has a price on the city page)?
pg = main.drop_duplicates(["product_slug", "city_sub"]).assign(offered=lambda x: x["price_kzt"].notna().astype(int))
print(pg.groupby("city_group")["offered"].agg(["mean", "size"]).round(3))
print(pg.groupby("city")["offered"].mean().sort_values().round(3))
chi2e, pe, _, _ = stats.chi2_contingency(pd.crosstab(pg["city_group"], pg["offered"]))
print(f"EXPLORATORY chi-square = {chi2e:.1f}, p = {pe:.2g}")
# E2: among cities where the item IS offered, in-stock share by group
off = main[main["price_kzt"].notna()]
print(off.groupby("city_group")["in_stock"].mean().round(3))
""")

md("Persistence: pairs seen on both snapshots, how many stayed at zero.")

code("""
snaps = sorted(clean["snapshot_date"].dt.strftime("%Y-%m-%d").unique())
if len(snaps) >= 2:
    a = clean[clean["snapshot_date"] == snaps[0]].set_index(["product_slug", "pharmacy_id"])["in_stock"]
    b = clean[clean["snapshot_date"] == snaps[-1]].set_index(["product_slug", "pharmacy_id"])["in_stock"]
    both = pd.concat({"first": a, "last": b}, axis=1).dropna()
    print(f"pairs on both dates: {len(both)}")
    print(pd.crosstab(both["first"], both["last"], rownames=[snaps[0]], colnames=[snaps[-1]]))
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
ExecutePreprocessor(timeout=600, kernel_name="python3").preprocess(nb, {"metadata": {"path": "."}})
nbf.write(nb, "analysis.ipynb")
print("analysis.ipynb written and executed")
