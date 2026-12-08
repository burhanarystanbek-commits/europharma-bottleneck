# Europharma — is the regional pharmacy shelf the bottleneck?

DA Project 2, Task 2 (B2B bottleneck). Company: **Europharma** (pharmacy chain, Kazakhstan).

**Question.** Medicines go supplier → Europharma warehouse → hub cities (Almaty, Astana, Shymkent) →
regional cities → pharmacy shelf. Is the last link, the regional pharmacy shelf, where medicines go missing?

**Data.** Real stock data from the public website europharma.kz, collected by our own scraper:
150 random medicines × 12 cities × every Europharma pharmacy in them, night of 2026-12-07/08
(plus a partial snapshot on 2026-12-04). Clean file: 22,415 rows × 20 columns.

## Results (α = 0.05, hypotheses pre-registered in `docs/hypotheses.md`)

| # | H0 | Result | Decision |
|---|---|---|---|
| 1 | In-stock share is the same in hub and regional cities | hub 55.2% vs regional 55.7%, χ² p = 0.56 (per-medicine paired t-test p = 0.77) | H0 not rejected |
| 2 | In-stock share is the same for cheap (≤ 4,325 ₸) and other medicines | 55.6% vs 55.1%, χ² p = 0.58 | H0 not rejected |
| 3 | Regional price − Almaty price = 0 | regional is 1.6% (170 ₸) lower, paired t p = 0.015 | H0 rejected (opposite to H1) |

Exploratory (not pre-registered): 21.0% of medicine–city pairs are **not offered at all** in regional
cities vs 6.3% in hubs. The gap is in the regional assortment list, not in how full the shelves are.

## Files

| File | What it is |
|---|---|
| `data_raw.csv` | Raw scrape, every field as text, exactly as shown on the site (pharmacy level) |
| `data_raw_city_prices.csv` | Raw scrape of the «Наличие в городах» tab (price per city) |
| `data_clean.csv` | Clean dataset: one row = medicine × pharmacy × snapshot date |
| `analysis.ipynb` | Every cleaning step, the hypothesis tests and the chart, already executed |
| `data_note.pdf` | Sources with URLs and dates, what is in and missing from the data, bias check, limits |
| `memo.pdf` | One page: Problem → Bottleneck → H1 → H0 → Result → Advice |
| `docs/` | Data dictionary, pre-registered hypotheses, list of public sources |
| `outputs/` | Cleaning log, test results, chart |
| `scraper/` | Code that collected the data (`collect_products.py`, then `scrape_stock.py <date>`) |

## Reproduce

```bash
pip install pandas numpy scipy matplotlib nbformat nbconvert ipykernel requests reportlab
python make_notebook.py   # rebuilds and runs analysis.ipynb from data_raw.csv
python make_pdfs.py       # rebuilds memo.pdf and data_note.pdf
```

To collect new data: `cd scraper && python scrape_stock.py 2026-12-15` (about 3 hours, ~1 request per second,
only pages allowed by robots.txt).

No personal data: only pharmacy addresses and public product facts.
