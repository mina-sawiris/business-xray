# Delivery Problems — Metrics, Investigation Logic & Test Cases (Stage 3)

## 1. Key Delivery Metrics & Denominators
- **Total Orders (`total_orders`)**: All orders across every `order_status` in `order_delivery.csv` (99,441 orders).
- **Known Delivery Outcome (`on_time` + `late`)**: Orders where `delivery_outcome` is either `on_time` or `late` (96,470 orders).
- **Unknown Delivery Outcome (`unknown`)**: Orders where delivery outcome cannot be determined (2,971 orders), due to `in_progress`, `canceled_or_unavailable`, `delivered_missing_date`, or `status_conflict`.
- **Late Delivery Rate (`late_rate`)**: `late / (on_time + late)` (0.0677 or ~6.77%). Excludes `unknown` orders so incomplete/canceled orders do not distort delivery performance.
- **Late Rate Excluding Date Issues (`late_rate_excl_date_issues`)**: `late / (on_time + late)` after removing rows where `has_date_issue` is true.
- **Delay Buckets (`delay_bucket`)**: Categorizes delay days (`On time / early`, `1-3 days late`, `4-7 days late`, `8+ days late`).
- **Carrier Handoff Status (`handoff_status`)**: Compares seller/carrier handoff against shipping deadline (`on_time`, `late`, `unknown`).

## 2. Investigation Logic & Possible Causes
1. **Check Handoff Impact (`late_by_handoff`)**: Compare `late_rate` when `handoff_status == "late"` vs. `handoff_status == "on_time"` to distinguish seller dispatch delays from carrier/transit delays.
2. **Inspect Delay Severity (`delay_bucket`)**: Identify whether delays are minor (`1-3 days late`) or severe (`8+ days late`), which strongly correlate with lower customer review scores.
3. **Check Data Quality Flags (`has_date_issue`)**: Review date anomalies (such as `carrier_before_approval` or missing dates) before drawing conclusions.
4. **Distinguish Facts from Hypotheses**: State observed counts/rates from the data first, then list possible operational causes and external best practices (with source URLs when web search is used).

## 3. Sample Test Questions
1. What is the late delivery rate among orders with a known delivery outcome?
2. How does the late delivery rate compare between orders with late carrier handoff (`handoff_status = late`) and on-time handoff (`handoff_status = on_time`)?
3. Which delay bucket (`1-3 days late`, `4-7 days late`, `8+ days late`) has the highest order count?
4. How many orders have an `unknown` delivery outcome, and what are the main reasons?
5. What are common e-commerce best practices to reduce late carrier handoffs? (Use external web search and cite URLs.)