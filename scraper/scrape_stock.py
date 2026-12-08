"""Step 2: one snapshot of stock for the sampled products.

For every sampled product and every city with 3+ Europharma pharmacies, open the
product page on that city's subdomain and save, as scraped (raw strings):
  raw_pharmacy_stock.csv  one row per pharmacy that the page lists as holding the item
                          (a product-city pair with no pharmacy listed gets one row with
                          empty pharmacy fields, so it is not lost)
  raw_city_stock.csv      the "Наличие в городах" tab of the Almaty page: price and units per city
Resumable: pairs already in the output for this snapshot date are skipped.

Usage: python scrape_stock.py [YYYY-MM-DD]   (default: today)
"""
import csv
import datetime as dt
import json
import pathlib
import sys

import fetch
import parse

SNAP = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
OUT = pathlib.Path(__file__).resolve().parent.parent   # repo root
PH_FILE = OUT / "data_raw.csv"                 # pharmacy level ("Наличие в аптеках")
CITY_FILE = OUT / "data_raw_city_prices.csv"   # city level ("Наличие в городах")

cities = json.load(open("cities_pharmacies.json", encoding="utf-8"))
# 'arys' serves Almaty's list (no own pharmacies), so it is excluded on purpose.
CITY_SUBS = [k for k, v in cities.items() if len(v["pharmacies"]) >= 3 and k != "arys"]
products = [r["slug"].strip("/") for r in csv.DictReader(open("product_sample.csv", encoding="utf-8"))]

PH_COLS = ["snapshot_date", "scraped_at", "city_sub", "product_slug", "product_id", "product_name",
           "price_page_raw", "availability_page", "prescription_status", "country", "manufacturer",
           "breadcrumbs", "pharmacy_title", "pharmacy_address", "stock_badge", "stock_units_raw"]
CITY_COLS = ["snapshot_date", "scraped_at", "product_slug", "city_name", "price_raw", "city_units_raw"]


def done_pairs():
    if not PH_FILE.exists():
        return set()
    return {(r["product_slug"], r["city_sub"]) for r in csv.DictReader(open(PH_FILE, encoding="utf-8"))
            if r["snapshot_date"] == SNAP}


def writer(path, cols):
    new = not path.exists()
    f = open(path, "a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=cols)
    if new:
        w.writeheader()
    return f, w


done = done_pairs()
fph, wph = writer(PH_FILE, PH_COLS)
fcity, wcity = writer(CITY_FILE, CITY_COLS)
print(f"snapshot {SNAP}: {len(products)} products x {len(CITY_SUBS)} cities; already done {len(done)}", flush=True)

for n, slug in enumerate(products, 1):
    for sub in CITY_SUBS:
        if (slug, sub) in done:
            continue
        try:
            h = fetch.get(fetch.city_url(sub, "/" + slug), cache_dir=SNAP)
        except RuntimeError as e:
            print("SKIP", slug, sub, e, flush=True)
            continue
        now = dt.datetime.now().isoformat(timespec="seconds")
        info = parse.product_info(h)
        base = {"snapshot_date": SNAP, "scraped_at": now, "city_sub": sub, "product_slug": slug,
                "product_id": info.get("product_id"), "product_name": info.get("name"),
                "price_page_raw": info.get("price_page_raw"),
                "availability_page": info.get("availability_page"),
                "prescription_status": info.get("prescription_status"),
                "country": info.get("char:Страна"), "manufacturer": info.get("char:Производитель"),
                "breadcrumbs": info.get("breadcrumbs")}
        rows = parse.pharmacy_stock(h)
        for r in rows or [{}]:
            wph.writerow({**base, **{k: r.get(k) for k in
                                     ["pharmacy_title", "pharmacy_address", "stock_badge", "stock_units_raw"]}})
        if sub == "almaty":
            for c in parse.city_stock(h):
                wcity.writerow({"snapshot_date": SNAP, "scraped_at": now, "product_slug": slug, **c})
        fph.flush(); fcity.flush()
    print(f"[{n}/{len(products)}] {slug}", flush=True)
print("DONE", SNAP, flush=True)
