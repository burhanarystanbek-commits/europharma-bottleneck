# Data dictionary — `data/data_clean.csv`

One row = one sampled medicine × one Europharma pharmacy × one snapshot date.
Missing-value code in the clean file: empty cell. Only `price_kzt` (item not offered in that city), `product_id` and `manufacturer` can be empty.

| Column | Meaning | Type | Unit | Allowed range / values | Missing code |
|---|---|---|---|---|---|
| snapshot_date | Day the pages were scraped | date | YYYY-MM-DD | 2026-12-04 (partial), 2026-12-07 (full) | — |
| scraped_at | Exact time the product-city page was opened | datetime | local time (UTC+5) | within the snapshot day | — |
| city | City of the pharmacy | categorical | — | 12 cities with 3+ Europharma pharmacies | — |
| city_sub | City code = europharma.kz subdomain | categorical | — | almaty, ast, shymkent, aqtobe, qyzylorda, oskemen, oral, turkestan, taraz, taldyqorgan, aqtau, krg | — |
| city_group | Hub (Almaty, Astana, Shymkent) or regional city | categorical | — | hub, regional | — |
| pharmacy_id | Pharmacy key = city_sub + pharmacy number | categorical | — | e.g. almaty-57 | — |
| pharmacy_no | Pharmacy number from its name ("Аптека №57") | categorical (text) | — | 1–999 | — |
| product_id | Site's internal product id | categorical (text) | — | digits | empty |
| product_slug | Product page address on europharma.kz | categorical (text) | — | url slug | — |
| product_name | Medicine name as shown on the site | text | — | — | — |
| category | Therapeutic category (4th breadcrumb) | categorical | — | e.g. Анальгетики, Антибиотики | unknown |
| rx_status | OTC (no prescription) or prescription-only | categorical | — | OTC, PrescriptionOnly, unknown | unknown |
| origin | Country of manufacture: Kazakhstan or imported | categorical | — | domestic, imported, unknown | unknown |
| manufacturer | Manufacturer name as shown (may be cut by the site) | text | — | — | empty |
| price_kzt | Price of the item in that city | numeric (int) | tenge | 1–500,000 | empty = item not offered in that city (row kept, in_stock = 0) |
| price_band | Product's reference price (Almaty price, else median city price) at or below 1 MRP 2026 (4,325 ₸, deregulation threshold) or above | categorical | — | cheap_le_1MRP, above_1MRP | product dropped if no price in any city |
| pharmacies_in_city | Number of Europharma pharmacies in that city in the grid | numeric (int) | pharmacies | 3–40 | — |
| stock_units | Units of the item in that pharmacy (0 = pharmacy not listed as holding it) | numeric | packs | ≥ 0 | — |
| stock_badge | Site's own stock label | categorical | — | full ("с запасом"), small ("мало"), none | — |
| **in_stock** | **Target for H0-1 and H0-2**: 1 if stock_units > 0 | binary (int) | — | 0, 1 | — |

Raw files (`data/raw/`) keep every field exactly as scraped (text), e.g. `stock_units_raw = "633.000"`,
`price_page_raw = "4 260"`. The cleaning notebook converts them.
