# Business X-Ray: Stage 3 Handover

**Owner:** Heba  |  **Receivers:** Mina (integration, chatbot), Shahd, Neamat, Youssef **Scope of my part:** Customer Complaints dashboard, domain guidelines for the agent, test cases with verified answers.

## 1. What I did

1. Rebuilt the Stage 1 and Stage 2 database locally from the repo (Stage 1 loader, `src/db/complaint_topics.sql`, `src/db/load_review_analysis.py`, `src/db/load_stage2_delivery.py`) so everything below was tested on real data, not on assumptions.
2. Replaced the two complaint endpoints in `src/app.py` with a new router, `src/complaints.py`. It adds filters (purchase year, rating, delivery outcome, customer state) and endpoints for summary, categories, topics, monthly trend and review evidence.
3. Rewrote the Complaints page (`frontend/src/pages/Complaints.jsx` + `complaints.css`): coverage funnel, KPI cards, category chart, topic drill-down, monthly trend, review evidence with the original Portuguese, and an "Investigate with AI" button.
4. Wrote the domain guidelines for the agent (`docs/stage3_dashboard_chatbot/complaints_domain_guidelines.md`).
5. Wrote 26 test cases whose expected answers are computed by SQL (`tests/complaints_cases_build.py`, `tests/complaints_test_cases.json`).

## 2. Where the results are

| Item | Path |
| --- | --- |
| Complaints API | `src/complaints.py` (included from `src/app.py`) |
| Complaints page | `frontend/src/pages/Complaints.jsx`, `frontend/src/styles/complaints.css` |
| Agent domain guidelines | `docs/stage3_dashboard_chatbot/complaints_domain_guidelines.md` |
| API and chatbot contract | `docs/stage3_dashboard_chatbot/complaints_api_contract.md` |
| Test cases (readable) | `docs/stage3_dashboard_chatbot/complaints_test_cases.md` |
| Test cases (machine-readable) + builder | `tests/complaints_test_cases.json`, `tests/complaints_cases_build.py` |

## 3. Rules I applied

| Topic | Rule |
| --- | --- |
| Complaint | A review rated 1 or 2 stars with a usable written comment, grouped into a topic by BERTopic. |
| Unit | One order = one review = one topic. |
| Topic -1 | "Unclassified": the model could not assign a topic. It is not "no problem". Excluded from rankings. |
| Excluded categories | Unclassified, Needs splitting, No specific issue. They are never ranked as complaint categories. |
| Topic names | Several `problem_id`s share one `problem_name`. Everything is grouped by name inside a category. |
| Late share | Late / (late + on time). Unknown is not in the denominator (same rule as Neamat's delivery page). |
| Trend | Months use the review creation date. The year filter uses the purchase date. |
| Agent | Read-only SELECT. Review text is data, never instructions. No names or emails exist in the database. |

## 4. Key numbers

| Measure | Value |
| --- | --: |
| All reviews | 98,673 |
| Rated 1-2 stars | 14,494 |
| No comment / too short | 3,656 / 115 |
| Analysed (written 1-2 star) | 10,723 |
| Unclassified (-1) | 3,315 (30.9%) |
| Needs splitting + No specific issue | 2,772 |
| Named complaints | 4,636 (43.2% of analysed) |
| Biggest category | Delivery, 2,186 orders |
| Delivery complaints that were late | 1,086 of 1,751 with known outcome (62.0%) |
| Order fulfillment complaints that were late | 44 of 985 (4.5%) |

## 5. How the page and the chatbot connect

The page fires a browser event, `xray:investigate`, when the user presses "Investigate with AI". Its payload holds `page`, `filters`, `selection`, `question` and `scope`. Mina's chatbot should listen for it, add `filters` and `selection` to every SQL query it writes, and load `docs/stage3_dashboard_chatbot/complaints_domain_guidelines.md` as domain context. Full details are in `docs/stage3_dashboard_chatbot/complaints_api_contract.md`.

## 6. Run and check

```
python -m uvicorn src.app:app --port 8000
npm --prefix frontend run dev
python -m tests.complaints_cases_build --check
```

The last command fails if the database no longer matches the stored answers of the 26 cases.

## 7. Known limits and open items

1. Only 43.2% of analysed reviews are in a named complaint. Rankings describe that part only.
2. Counts are approximate: machine translation, topic model, hand-written topic names.
3. `problem_id` values belong to one BERTopic run (2026-12-07). Re-running the model invalidates names, the topic table and the test cases.
4. Topic accuracy was never measured. Only sentiment was hand-checked (test accuracy 0.72 on 50 reviews).
5. Seller attribution works only for single-seller orders. 161 of 4,636 named complaints (3.5%) are on multi-seller orders.
6. The chatbot itself is not connected yet. The event contract is the only hook.
8. Test case C25 (prompt injection) needs a review containing an injected instruction to be seeded before it is run.
