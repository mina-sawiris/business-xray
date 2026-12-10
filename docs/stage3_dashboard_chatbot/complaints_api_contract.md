# Complaints API and chatbot hook (Stage 3)

All endpoints are read-only `GET`s in `src/complaints.py`. Every response covers reviews rated 1-2 stars only.

## Shared filters (all optional)
`year` (2016-2018, purchase year), `score` (1 or 2), `delivery` (`late` | `on_time` | `unknown`), `state` (two letters). Invalid values return 422.

| Endpoint | Returns |
|---|---|
| `GET /api/complaints/filters` | `{years[], states[]}` |
| `GET /api/complaints/summary` | funnel counts (`low_star_reviews`, `analyzed`, `no_comment`, `too_short`, `unclassified`, `mixed_or_unspecific`, `named`), `avg_score`, `one_star_share`, `named_share_of_analyzed`, `unclassified_share_of_analyzed`, `named_late`, `named_known_delivery`, `named_late_share` |
| `GET /api/complaints/categories` | named categories: `category`, `orders`, `topics`, `avg_score`, `one_star_share`, `late_orders`, `known_delivery_orders` |
| `GET /api/complaints/topics?category=` | topics of one category (merged by name): `problem_name`, `orders`, `avg_score`, `late_orders`, `known_delivery_orders` |
| `GET /api/complaints/trend?category=` | `[{month, orders}]` by review-creation month, optional category |
| `GET /api/complaints/reviews?category=&problem=&after=&strong_only=` | 10 reviews per page (`next` is the keyset cursor): English and original text, `topic_probability`, dates, `delivery_outcome`, `delay_days` |

Rates are fractions (multiply by 100 for display). The old `/api/complaints` and `/api/complaints/reviews` shapes are replaced.

## Chatbot hook
The page dispatches a browser event when the user presses "Investigate with AI":

```js
window.addEventListener('xray:investigate', e => e.detail)
// {
//   page: 'complaints',
//   filters: { year: '2018', score: '', delivery: 'late', state: '' },   // '' = no filter
//   selection: { category: 'Delivery', problem: 'Delivery delay' },      // null when nothing chosen
//   question: 'Investigate the Delivery delay complaints: ...',
//   scope: 'Written reviews rated 1-2 stars; topic -1 ...'
// }
```
The chatbot should put `filters` and `selection` into the prompt and apply them to every SQL query it writes, and should load `docs/stage3_dashboard_chatbot/complaints_domain_guidelines.md` as domain context.
