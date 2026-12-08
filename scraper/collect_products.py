"""Step 1: list medicine products from the catalog, then draw a fixed random sample.

Usage: python collect_products.py [max_pages]
Writes product_list.csv (all found) and product_sample.csv (sample, seed 42).
"""
import csv
import random
import re
import sys

import fetch

CATEGORY = "/catalog/lekarstvennye-sredstva"
NON_PRODUCT = {"/bcc-rassrochka", "/how-to-order", "/q-a", "/quality-control", "/privacy-policy",
               "/return-exchange-conditions", "/public-contract", "/public-offer-agreement",
               "/public-offer-loyalty-program"}
SAMPLE_SIZE = 150
SEED = 42

max_pages = int(sys.argv[1]) if len(sys.argv) > 1 else 200
seen = []
for page in range(1, max_pages + 1):
    html = fetch.get(fetch.city_url("almaty", f"{CATEGORY}?page={page}"))
    links = [l for l in dict.fromkeys(re.findall(r'href="(/[a-z0-9\-]+-[a-z0-9\-]+)"', html))
             if l not in NON_PRODUCT]
    new = [l for l in links if l not in seen]
    print(f"page {page}: {len(links)} links, {len(new)} new", flush=True)
    if not new:
        break
    seen.extend(new)

with open("product_list.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["slug"])
    w.writerows([[s] for s in seen])

random.seed(SEED)
sample = random.sample(seen, min(SAMPLE_SIZE, len(seen)))
with open("product_sample.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["slug"])
    w.writerows([[s] for s in sample])
print("products found:", len(seen), "sampled:", len(sample))
