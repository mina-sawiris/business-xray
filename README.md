# business-xray
An AI-powered business intelligence platform that combines customer feedback and operational data to uncover root causes and deliver actionable business insights.

## Problem
Online marketplaces collect thousands of customer reviews, most written in free text and many in a language the analysts do not read. Order data (dates, sellers, deliveries) is kept separately. Managers can see that ratings drop, but not *what* customers complain about or *which* operational failure caused it. On the Olist marketplace, 11.5% of reviews are 1 star. Orders delivered 8+ days late average 1.70 stars, against 4.29 for orders that arrived on time.

## Solution
Business X-Ray links what customers **say** with what the order records **show**:

- **Cleaned, validated database** of about 100k Olist orders (9 tables, all keys and foreign keys checked), loaded into PostgreSQL.
- **Review translation** of Portuguese reviews to English with Azure AI Translator.
- **Sentiment labels** (positive / negative / mixed / neutral-unclear) for 42,479 written reviews, checked against 100 hand-labelled reviews.
- **Complaint topics**: BERTopic groups 10,723 written 1-2 star reviews into 100 topics. The topics were named by hand and grouped into categories (Delivery, Order fulfillment, Product quality, ...).
- **Delivery outcomes** for every order: on time, late or unknown, plus whether the seller missed the carrier handoff deadline.
- **Web dashboard** with three pages: Commerce Overview, Customer Complaints (drill down from category to topic to the original reviews) and Delivery Analytics.
- **AI chatbot (text-to-SQL agent)**: answers business questions in plain language. It turns each question into one validated, read-only SQL query and runs it under a restricted database role. "Investigate with AI" on the Complaints page opens the chatbot with the page's current filters and selection.

## Architecture
![Architecture](docs/architecture.png)
- **Data pipeline (`src/data`)**: audits the raw Olist CSVs, applies the cleaning rules (`docs/cleaning_rules.md`), writes `data/processed/`, loads PostgreSQL and validates row counts and keys.
- **NLP / analytics (`src/analytics/stage2`, BERTopic notebooks)**: translation (Azure AI Translator), sentiment scoring (`cardiffnlp/twitter-roberta-base-sentiment-latest`), complaint topic modelling (BERTopic + `all-MiniLM-L6-v2` embeddings) and delivery-outcome analysis.
- **PostgreSQL database (Neon in production, PostgreSQL 16 in Docker locally)**: Stage 1 tables and views (`dashboard_kpis`, `order_metrics`), plus `complaint_topics`, review-level topic assignments, `order_delivery` and `delivery_summary`.
- **FastAPI backend (`src/app.py`, `src/complaints.py`)**: read-only `/api/...` endpoints for overview, commerce, delivery and complaints, with filters for year, rating, delivery outcome and state.
- **React + Vite frontend (`frontend/`)**: the three dashboard pages and the chatbot. "Investigate with AI" sends the `xray:investigate` event with the page, filters and selection to the chatbot.
- **Text-to-SQL agent (`src/agent/text_to_sql`)**: powers the chatbot. It builds the schema context from the live database and loads the complaints domain guidelines. Each query passes a `sqlglot` validator (one SELECT, approved tables only) and runs as the read-only `xray_agent` role with a 10 s timeout and a 200-row limit. Failed queries are retried with the error message as feedback.

## Screenshots
![UI](docs/ui.png)

## Live Demo
https://business-xray-1.vercel.app

- [Commerce Overview](https://business-xray-1.vercel.app/#overview)
- [Customer Complaints](https://business-xray-1.vercel.app/#complaints)
- [Delivery Analytics](https://business-xray-1.vercel.app/#delivery)

## Tech Stack
| Layer | Tools |
|---|---|
| Frontend | React 19, Vite 8, oxlint |
| Backend / API | Python 3.12, FastAPI, Uvicorn, SQLAlchemy, psycopg2, pandas, sqlglot (SQL validation) |
| Models / NLP | Azure AI Translator, Hugging Face `cardiffnlp/twitter-roberta-base-sentiment-latest` (sentiment), BERTopic 0.17 + sentence-transformers `all-MiniLM-L6-v2` + UMAP + HDBSCAN (topics) |
| Database | PostgreSQL 16 (Docker, local), Neon serverless PostgreSQL (production) |
| Deployment | Vercel (frontend + FastAPI backend); `render.yaml` also included for Render |
| Analysis / testing | Jupyter, matplotlib, plotly, pytest |

## Dataset
**[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)** (Kaggle).

- About 100k orders from a Brazilian marketplace, September 2016 to October 2018, in 9 linked tables: orders (99,441), order items (112,650), payments (103,886), reviews (98,673), customers (99,441), sellers (3,095), products (32,951), category translation and geolocation.
- Reviews have a 1-5 star score and an optional comment in Portuguese (41.3% have text).
- **Why this dataset:** it is one of the few public datasets where customer feedback (stars and free text) can be joined to operational records of the same order (purchase, carrier and delivery dates, estimated delivery, seller, product). That join is what root-cause analysis needs.
- Quality issues and how they were handled are in [docs/dataset_quality_overview.md](docs/dataset_quality_overview.md), [docs/cleaning_rules.md](docs/cleaning_rules.md) and [docs/data_dictionary.md](docs/data_dictionary.md).

## Experiments & Results
| Experiment | Setting | Result |
|---|---|---|
| Sentiment model selection | `cardiffnlp/twitter-roberta-base-sentiment-latest` vs `nlptown/bert-base-multilingual-uncased-sentiment`, 50 hand-labelled development reviews | Cardiff 76% accuracy / macro-F1 0.656; NLP Town 64% / 0.510 → Cardiff chosen |
| Sentiment final test | Frozen Cardiff config (confidence 0.6, mixed threshold 0.15, sentence split), 50 held-out hand-labelled reviews | **72% accuracy, macro-F1 0.588** (positive 15/16, negative 15/21, mixed 6/10, neutral 0/3) |
| Complaint topic modelling | BERTopic, `all-MiniLM-L6-v2`, min cluster size 20, seed 42, on 10,723 written 1-2 star reviews | 100 topics; 4,636 reviews (43.2%) in named complaints, 3,315 (30.9%) unclassified; Delivery is the largest category (2,186 orders) |
| Delivery outcome analysis | Delivered date vs estimated date (date only), 96,470 delivered orders | Late delivery rate **6.77%** (6,534 orders) |
| Seller handoff vs late delivery | Carrier pickup vs shipping deadline, single-seller orders | Late delivery 20.93% when the handoff was late vs 5.44% when it was on time |
| Delay vs rating | Average review score by delay bucket | 8+ days late: 1.70 stars vs 4.29 on time or early |
| Complaints data checks | 26 test cases with SQL-computed expected answers (`tests/complaints_cases_build.py --check`) | 26 cases with verified answers, including a prompt-injection case; `--check` fails if the database drifts |
| Text-to-SQL safety | `sqlglot` validator, unit tests for allowed and blocked queries (`tests/test_sql_validator.py`) | Non-SELECT, multi-statement and non-approved-table queries are rejected |

## Installation
```bash
git clone https://github.com/mina-sawiris/business-xray.git
cd business-xray
pip install -r requirements.txt
pip install -r requirements-sql-agent.txt        # only for the text-to-SQL agent

# 1. Database (PostgreSQL 16 in Docker)
cp .env.example .env                             # Windows: copy .env.example .env, then set the password
docker compose up -d
python -m src.data.load_postgres                 # creates schema + loads data/processed/*.csv
python -m src.data.validate_db                   # row counts, key integrity, join safety

# 2. Stage 2 results
#   run data/stage2/olist bertopic/bertopic_output/Business_XRay_Neon_Stage2.sql in your database
python "data/stage2/olist bertopic/bertopic_output/load_review_analysis.py" \
       "data/stage2/olist bertopic/bertopic_output/reviews_with_problem_id.csv" --apply
python -m src.db.load_stage2_delivery

# 3. Run the app
python -m uvicorn src.app:app --port 8000        # API on http://localhost:8000
npm --prefix frontend install
npm --prefix frontend run dev                    # dashboard (Vite dev server)

# 4. Tests
python -m pytest tests
python -m tests.complaints_cases_build --check
```
More detail: [DB_SETUP.md](DB_SETUP.md). Production uses `DATABASE_URL` (Neon), and the agent uses `AGENT_DATABASE_URL` (read-only `xray_agent` role).

## Project Structure
```
business-xray/
├── data/                                           # datasets and analysis outputs
│   ├── processed/                                  # cleaned tables loaded into PostgreSQL
│   │   ├── excluded/                               # older duplicate reviews (not loaded)
│   │   │   └── order_reviews_superseded.csv
│   │   ├── customers.csv
│   │   ├── geolocation.csv
│   │   ├── order_items.csv
│   │   ├── order_payments.csv
│   │   ├── order_reviews.csv
│   │   ├── orders.csv
│   │   ├── product_category_translation.csv
│   │   ├── products.csv
│   │   └── sellers.csv
│   ├── raw/                                        # original Olist CSVs
│   │   ├── data-comparison.ipynb
│   │   ├── olist_customers_dataset.csv
│   │   ├── olist_geolocation_dataset.csv
│   │   ├── olist_order_items_dataset.csv
│   │   ├── olist_order_payments_dataset.csv
│   │   ├── olist_order_reviews_dataset.csv
│   │   ├── olist_order_reviews_dataset_translated.csv
│   │   ├── olist_orders_dataset.csv
│   │   ├── olist_products_dataset.csv
│   │   ├── olist_sellers_dataset.csv
│   │   └── product_category_name_translation.csv
│   └── stage2/                                     # NLP and delivery analysis outputs
│       ├── audit/                                  # review text vs star-rating mismatch review
│       │   └── mismatch_review.xlsx
│       ├── delivery/                               # on-time / late outcome per order
│       │   ├── delivery_summary.csv
│       │   └── order_delivery.csv
│       ├── olist bertopic/                         # complaint topic modelling
│       │   ├── bertopic_output/                    # saved BERTopic run and topic names
│       │   │   ├── bertopic_model/                 # trained BERTopic model
│       │   │   │   ├── config.json
│       │   │   │   ├── ctfidf.safetensors
│       │   │   │   ├── ctfidf_config.json
│       │   │   │   ├── topic_embeddings.safetensors
│       │   │   │   └── topics.json
│       │   │   ├── Business_XRay_Neon_Stage2.sql   # creates and fills complaint_topics
│       │   │   ├── embeddings.npy
│       │   │   ├── embeddings_source_rows.npy
│       │   │   ├── load_review_analysis.py         # loads review translations + topics
│       │   │   ├── problem_monthly_counts.csv
│       │   │   ├── problems_clean.csv
│       │   │   ├── problems_clean_edited.csv
│       │   │   ├── problems_edited.xlsx
│       │   │   ├── problems_for_editing.xlsx
│       │   │   ├── README.md
│       │   │   ├── reviews_with_problem_id.csv
│       │   │   └── run_config.json
│       │   ├── bertopic_olist_1000.ipynb
│       │   ├── bertopic_olist_final.ipynb          # final topic-modelling notebook
│       │   └── translated_reviews.csv
│       ├── reviews/                                # translated reviews and hand labels
│       │   ├── _labeling/                          # 100-review hand-labelling sample
│       │   │   ├── labeling_sheet.csv
│       │   │   ├── labeling_sheet.xlsx
│       │   │   ├── sample_manifest_PRIVATE.csv
│       │   │   └── test_labels_PRIVATE.csv
│       │   ├── .azure_translation_cache.json
│       │   ├── development_labels.csv
│       │   ├── test_texts.csv
│       │   └── translated_reviews.csv
│       └── sentiment/                              # sentiment model comparison and test results
│           ├── dev_grid_cardiff.csv
│           ├── dev_grid_nlptown.csv
│           ├── dev_results.json
│           ├── evaluation.md
│           ├── frozen_config.json
│           ├── test_metrics.json
│           └── test_predictions.csv
├── docs/                                           # project documentation
│   ├── Handover/
│   │   └── Stage2 handover.md
│   ├── architecture.png                            # architecture diagram
│   ├── audit_report.md
│   ├── cleaning_log.md
│   ├── cleaning_rules.md
│   ├── complaints_api_contract.md                  # complaints API + chatbot event contract
│   ├── complaints_domain_guidelines.md             # domain rules for the agent
│   ├── complaints_test_cases.md
│   ├── data_dictionary.md                          # column-level description of every table
│   ├── dataset_quality_overview.md
│   ├── erd.md
│   ├── erd.png
│   ├── Stage 3 - heba Handover.md
│   ├── stage1_findings.md
│   ├── stage2-mina-handover.md
│   ├── stage2_delivery_handoff.md
│   └── Stage2_handover.md
├── frontend/                                       # React + Vite dashboard
│   ├── public/
│   │   ├── favicon.svg
│   │   └── icons.svg
│   ├── src/                                        # React components and styles
│   │   ├── assets/
│   │   │   ├── hero.png
│   │   │   ├── react.svg
│   │   │   └── vite.svg
│   │   ├── App.css
│   │   ├── App.jsx                                 # Commerce Overview + Delivery Analytics pages
│   │   ├── complaints.css
│   │   ├── Complaints.jsx                          # Customer Complaints page
│   │   ├── index.css
│   │   └── main.jsx
│   ├── .gitignore
│   ├── .oxlintrc.json
│   ├── index.html
│   ├── package-lock.json
│   ├── package.json
│   ├── README.md
│   └── vite.config.js
├── notebooks/                                      # EDA and KPI analysis
│   └── EDA_and_KPI.ipynb
├── src/                                            # Python backend and pipelines
│   ├── agent/                                      # AI agent
│   │   └── text_to_sql/                            # question → validated read-only SQL
│   │       ├── __init__.py
│   │       ├── check_access.py
│   │       ├── db.py
│   │       ├── engine.py
│   │       ├── executor.py
│   │       ├── schema_context.py
│   │       └── validator.py                        # sqlglot safety checks
│   ├── analytics/                                  # KPI metrics and Stage 2 scripts
│   │   ├── stage2/                                 # NLP and delivery analysis outputs
│   │   │   ├── analyze_delivery.py                 # delivery outcome analysis
│   │   │   ├── inspect_dev_errors.py
│   │   │   ├── sample_reviews_for_labeling.py
│   │   │   ├── score_sentiment.py                  # sentiment labelling
│   │   │   ├── split_labeled_sample.py
│   │   │   └── translate_reviews_azure.py          # Azure AI Translator
│   │   ├── __init__.py
│   │   ├── metrics.py                              # KPI definitions (pandas)
│   │   └── queries.sql
│   ├── data/                                       # audit, cleaning, loading, validation
│   │   ├── __init__.py
│   │   ├── audit.py
│   │   ├── clean.py                                # cleaning rules → data/processed
│   │   ├── load_postgres.py                        # creates schema + loads CSVs
│   │   ├── validate.py
│   │   ├── validate_db.py
│   │   └── verify_docs.py
│   ├── db/                                         # schema, connection, Stage 2 loader
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   ├── load_stage2_delivery.py
│   │   └── schema.sql
│   ├── __init__.py
│   ├── app.py                                      # FastAPI app (API + static dashboard)
│   ├── complaints.py                               # Complaints API router
│   └── requirements.txt
├── tests/                                          # data, delivery, SQL validator, complaint cases
│   ├── complaints_cases_build.py
│   ├── complaints_test_cases.json
│   ├── evaluate_sql.py
│   ├── test_data_quality.py
│   ├── test_delivery.py
│   └── test_sql_validator.py
├── .env.example
├── .gitignore
├── DB_SETUP.md
├── docker-compose.yml                              # local PostgreSQL 16
├── README.md
├── render.yaml                                     # Render deployment
├── requirements-sql-agent.txt
├── requirements-web.txt
├── requirements.txt
└── vercel.json                                     # Vercel deployment
```

## Team
- **Mina Sawiris**: integration; BERTopic complaint analysis, Neon database integration, web dashboard (backend and frontend), SQL agent database access, chatbot.
- **Heba Khattab**: data audit and cleaning; review translation (Azure AI Translator); hand-labelled sentiment sample; Customer Complaints page and API; agent domain guidelines and test cases.
- **Shahd Amgad**: EDA and KPI metrics; sentiment analysis; text-to-SQL engine and validator.
- **Neamat Hassan**: delivery-outcome and seller-handoff analysis, delivery loader and tests.
- **Youssef Ghaly**: database schema and loading; review/rating mismatch audit.
