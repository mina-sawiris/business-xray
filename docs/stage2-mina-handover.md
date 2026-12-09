# Business X-Ray — Complaint Analysis & Website Handover

**Owner:** Mina  
**Scope:** BERTopic complaint analysis, Neon integration, the three dashboard pages, and database access for the planned SQL agent.

## 1. What Mina analyzed

The project started with **98,673 review records**. Mina used the English translations of written reviews rated **1 or 2 stars** to answer a business question: *What problems do customers describe when they give an order a low rating?*

The final run analyzed **10,723 reviews** with at least two words. It used `all-MiniLM-L6-v2` to represent similar comments numerically, then BERTopic to group them. The model produced **100 topics**. Each topic’s keywords and ten example reviews helped assign an English problem name and a broader category.

| Outcome | Reviews | How the website uses them |
|---|---:|---|
| Assigned to a named complaint | 4,636 | Included in the complaint ranking |
| Mixed issues (`Needs splitting`) | 2,688 | Kept for further review. The topic contains several problems |
| No specific issue | 84 | Kept in the analysis totals |
| Unclassified (`problem_id = -1`) | 3,315 | Counted as analyzed and excluded from the ranking |
| **Total analyzed** | **10,723** | **Denominator for the 30.9% unclassified rate** |

A blank `problem_id` means the review never entered the model. For example, **3,656 low-score reviews had no written comment**. A value of `-1` means the model processed the text but could not assign it to a topic.

**How to interpret the results.** Delivery is the largest named category, with **2,186 of the 4,636** reviews in the ranking. That describes the complaints we could identify in this run. The results are approximate because one review can mention several problems, and the model assigns it one topic.

## 2. How to trace a number back to a review

In Neon, `order_reviews` holds the original Portuguese text, the English translation, the star rating, and the assigned `problem_id`. The `complaint_topics` table maps that ID to a problem name and category.

For example, topic `5` is **“Fewer units received than ordered”**, under **“Order fulfillment.”** The saved run assigned **192 reviews** to it. Open **Customer Complaints → Order fulfillment → Fewer units received than ordered** to read the reviews behind that count.

| Start here | What to look for |
|---|---|
| [Final BERTopic notebook](../data/stage2/olist%20bertopic/bertopic_olist_final.ipynb) | The workflow used for the full analysis. The separate `1000` notebook was the trial |
| [Saved run configuration](../data/stage2/olist%20bertopic/bertopic_output/run_config.json) | Exact filters, model settings, and row counts |
| [Edited topic workbook](../data/stage2/olist%20bertopic/bertopic_output/problems_edited.xlsx) | Topic names, categories, keywords, and sample reviews |
| [BERTopic output folder](../data/stage2/olist%20bertopic/bertopic_output) | `reviews_with_problem_id.csv` for individual assignments, `problems_clean_edited.csv` for labels, and `load_review_analysis.py` for the Neon upload |

**Before rerunning:** Topic IDs belong to this saved run. A new run can assign different meanings to the same numbers. Keep the model, review assignments, and edited labels together.

## 3. What the website shows today

| Page | What a team member can do |
|---|---|
| [Commerce Overview](https://business-xray-1.vercel.app/#overview) | Select a purchase year. Explore gross item sales, average order value, monthly orders, leading categories, and the buyers, products, sellers, and rated orders covered by the database |
| [Customer Complaints](https://business-xray-1.vercel.app/#complaints) | See the scope and exclusions, open a complaint group, choose a topic, and read the translated reviews with their original star ratings |
| [Delivery Analytics](https://business-xray-1.vercel.app/#delivery) | Compare ratings for late and on-time deliveries, inspect category performance, and read late-delivery reviews translated from Portuguese to English |

**Customer Complaints** shows what customers reported. **Delivery Analytics** uses order dates to establish what was recorded. A customer saying “my order was late” and an order arriving after its estimated date are two distinct pieces of evidence.

## 4. SQL agent status

Mina created the `xray_agent` database role and configured a separate `AGENT_DATABASE_URL` for the backend. The **preview** returned `ready`, confirming the agent identity and the tested read permissions on sellers, order items, and delivery records.

The health-check code is on `main`. During the December 8 handover check, the [production health endpoint](https://business-xray-1.vercel.app/api/agent/health) returned `404`. Production verification was still open at that check. The chatbot itself is the next development task.

## 5. Decisions for the team

1. **Complaint ranking.** Keep the **4,636 named complaints** in the ranking and show the other outcomes separately. This lets us review mixed topics later without counting them as confirmed problems today.
2. **Seller questions.** For “Which sellers have the most late orders?”, show both the late-order count and the late rate. When discussing responsibility for a late handoff, start with single-seller orders because the handoff outcome is recorded per order.
3. **First chatbot milestone.** Verify the production connection, then test one complete seller-delivery question against a manually checked SQL result before adding more question types.
