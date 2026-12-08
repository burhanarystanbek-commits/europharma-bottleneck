# Pre-registered hypotheses (written 2026-12-07, before the 2026-12-07 snapshot was analysed)

Problem: medicines are missing from pharmacy shelves (news, 2026), while Europharma ships from a
small number of hub cities to 140+ pharmacies in 30+ cities.

Process: supplier → Europharma warehouse → hub cities (Almaty, Astana, Shymkent) → regional
cities → pharmacy shelf → customer.

Suspected bottleneck: the warehouse → regional pharmacy step (the last link of internal distribution).

Possible reasons the regional shelf is empty (non-overlapping):
1. Distribution: regional pharmacies are replenished less often / with less stock than hub pharmacies.  ← tested first (H0-1)
2. Assortment economics: cheap items (≤ 1 MRP = 4,325 ₸, deregulated since 2026-09-04) are stocked less.  (H0-2)
3. Cost to serve: moving goods to regions costs more, so regional prices are higher.  (H0-3)
4. Demand: regional pharmacies simply sell less (not testable with this data; noted as a limitation).

Unit of analysis: one product × one pharmacy on one snapshot date. Main tests use the full
snapshot of 2026-12-07. Significance level α = 0.05. All tests are two-sided.

| # | H1 (our guess) | H0 (tested) | Column(s) | Test |
|---|---|---|---|---|
| 1 | Regional pharmacies hold a sampled medicine less often than hub-city pharmacies | The share of product–pharmacy pairs in stock is the same in hub cities (Almaty, Astana, Shymkent) and in regional cities | `in_stock` by `city_group` | Chi-square 2×2; robustness: paired t-test on per-product in-stock shares |
| 2 | Cheap medicines (≤ 4,325 ₸) are in stock less often than more expensive ones | The share in stock is the same for cheap and non-cheap medicines | `in_stock` by `price_band` | Chi-square 2×2 |
| 3 | The same medicine costs more in regional cities than in Almaty | The mean difference (regional city price − Almaty price) of the same product is 0 | `price_kzt` by product, city | Paired t-test |

No other hypotheses will be tested and reported as findings. Any extra look at the data is
labelled "exploratory".
