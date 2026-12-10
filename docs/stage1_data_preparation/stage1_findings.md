# Stage 1 Findings: EDA & KPIs

 (EDA & Business Analytics)
**Data:** Olist prepared tables in `data/processed/` (see `cleaning_rules.md`)
**Code:** `notebooks/02_eda_and_kpis.ipynb` and `src/analytics/metrics.py`
**Period:** all orders for totals; Jan 2017 to Aug 2018 for trend charts (2016 and late 2018 are incomplete)

---

## 1. KPI definitions

| KPI | Formula | Grain / filter |
|---|---|---|
| Total Orders | `COUNT(DISTINCT order_id)` | all orders, all statuses |
| Sales order | order with at least 1 item and status not `canceled` / `unavailable` | order |
| Gross Item Value | `SUM(price)` | sales orders; freight excluded; **not profit** |
| Average Order Value | Gross Item Value / number of sales orders | sales orders |
| Average Review Score | `AVG(review_score)` | orders with a review (one review per order) |
| Late Delivery Rate | customer delivery date > estimated delivery date, divided by delivered orders | `status = delivered` and delivery date not null; dates compared, not times |
| Avg Delivery Days | `delivered_customer - purchase`, in days | same as above, excluding `has_timestamp_issue = True` |

Payment values are **not** used as revenue (see cleaning rule INT-04).

## 2. Headline numbers

| KPI | Value |
|---|---|
| Total Orders | 99,441 |
| Gross Item Value (BRL) | TODO (from notebook Section 4) |
| Average Order Value (BRL) | TODO |
| Average Review Score | TODO |
| Late Delivery Rate | 6.8% |
| Avg Delivery Days | TODO |

## 3. Findings

**Finding 1: Late delivery is strongly linked to bad reviews.**
Orders delivered 8+ days after the estimated date average **1.70** stars, versus **4.29** for orders delivered on time or early, a gap of about 2.6 points. Only 6.8% of delivered orders arrive late, so the problem is small in volume but costly per order.

**Finding 2: Sales are heavily concentrated geographically.**
São Paulo (SP) alone accounts for **38.3%** of Gross Item Value, and the top 3 states (SP, TODO, TODO) make up **63.4%**. Results in a few states largely determine overall performance.

**Finding 3: Reviews are mostly positive but polarized, and sales are spread across categories.**
57.8% of reviews are 5 stars, yet 11.5% are 1 star. The top category, health_beauty (TODO: add 2nd and 3rd), leads, but the top 3 categories together are only **25.9%** of Gross Item Value, so no single category dominates.

**Suggested focus for Stage 2:** find which states, sellers and categories have the highest late-delivery rates, since a late delivery costs about 2.6 review points.

## 4. Chart specifications (for the dashboard)

| Chart | Function (`metrics.py`) | Type | X | Y |
|---|---|---|---|---|
| Monthly trend | `monthly_trend(base)` | line | `purchase_month` | `orders`, `gross_item_value` |
| Top categories | `top_categories(tables, base)` | horizontal bar | `gross_item_value` | `product_category_name_english` |
| Review distribution | `review_distribution(base)` | bar | `review_score` | `orders` |
| Value by state | `revenue_by_state(base)` | bar | `customer_state` | `gross_item_value` |
| Delay vs review | `delay_vs_review(base)` | bar | `delay_bucket` | `avg_review_score` |

KPI cards: `get_kpis(base)` returns all six headline KPIs.

How to call: `tables = m.load_tables()` then `base = m.build_order_base(tables)`, with `from analytics import metrics as m` after `sys.path.insert(0, "src")`.

## 5. Caveats and known limitations

- Gross Item Value is **not profit**: the dataset has no cost data.
- 2016 and late 2018 are incomplete, so trends use Jan 2017 to Aug 2018.
- 768 orders have no review and are excluded from review averages.
- Findings show association, not proven causation.
- Results currently come from the prepared CSVs; they must be re-checked against PostgreSQL before Stage 1 sign-off.