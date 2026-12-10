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
- **AI assistant** on the Complaints and Delivery pages: answers business questions in plain language. The model calls tools and the backend runs read-only SQL under a restricted database role. "Investigate with AI" and "Ask AI" buttons open it with the page's filters and a ready question.

## Architecture
![Architecture](docs/images/architecture.png)
- **Data pipeline (`src/data`)**: audits the raw Olist CSVs, applies the cleaning rules (`docs/stage1_data_preparation/cleaning_rules.md`), writes `data/processed/`, loads PostgreSQL and validates row counts and keys.
- **NLP / analytics (`src/analytics/stage2`, BERTopic notebooks)**: translation (Azure AI Translator), sentiment scoring (`cardiffnlp/twitter-roberta-base-sentiment-latest`), complaint topic modelling (BERTopic + `all-MiniLM-L6-v2` embeddings) and delivery-outcome analysis.
- **PostgreSQL database (Neon in production, PostgreSQL 16 in Docker locally)**: Stage 1 tables and views (`dashboard_kpis`, `order_metrics`), plus `complaint_topics`, review-level topic assignments, `order_delivery` and `delivery_summary`.
- **FastAPI backend (`src/app.py`, `src/complaints.py`)**: read-only `/api/...` endpoints for overview, commerce, delivery and complaints, with filters for year, rating, delivery outcome and state.
- **React + Vite frontend (`frontend/`)**: the three dashboard pages (`frontend/src/pages/`) and the AI assistant panel (`frontend/src/components/AiChat.jsx`). "Investigate with AI" sends the `xray:investigate` event with the page, filters and selection to the chatbot.
- **AI assistant service (`chatbot_backend/`)**: a separate FastAPI service using Azure OpenAI (gpt-4.1-mini). The model never connects to the database: it calls tools and the backend runs the SQL. Fixed tools answer complaint questions; delivery tools judge lateness from promised vs actual delivery dates; `query_database` runs one model-written SELECT for other questions. Every query passes a `sqlglot` validator (one SELECT, approved tables only) and runs read-only as the `xray_agent` role with a row limit and a timeout. The validator and schema context started from the text-to-SQL module in `src/agent/text_to_sql`.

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
| AI assistant | Azure OpenAI gpt-4.1-mini (OpenAI SDK), tool calling, sqlglot validation |
| Deployment | Vercel, three services from `vercel.json`: frontend, dashboard API, AI assistant |
| Analysis / testing | Jupyter, matplotlib, plotly, pytest |

## Dataset
**[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)** (Kaggle).

- About 100k orders from a Brazilian marketplace, September 2016 to October 2018, in 9 linked tables: orders (99,441), order items (112,650), payments (103,886), reviews (98,673), customers (99,441), sellers (3,095), products (32,951), category translation and geolocation.
- Reviews have a 1-5 star score and an optional comment in Portuguese (41.3% have text).
- **Why this dataset:** it is one of the few public datasets where customer feedback (stars and free text) can be joined to operational records of the same order (purchase, carrier and delivery dates, estimated delivery, seller, product). That join is what root-cause analysis needs.
- Quality issues and how they were handled are in [docs/stage1_data_preparation/dataset_quality_overview.md](docs/stage1_data_preparation/dataset_quality_overview.md), [docs/stage1_data_preparation/cleaning_rules.md](docs/stage1_data_preparation/cleaning_rules.md) and [docs/stage1_data_preparation/data_dictionary.md](docs/stage1_data_preparation/data_dictionary.md).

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

## Where each stage lives
| Stage | Code | Data | Documents |
|---|---|---|---|
| 1. Data preparation | `src/data/`, `src/db/schema.sql`, `notebooks/02_eda_and_kpis.ipynb` | `data/raw/` → `data/processed/` | `docs/stage1_data_preparation/` |
| 2. Analysis (translation, sentiment, topics, delivery) | `src/analytics/stage2/`, `notebooks/03-04_bertopic_*`, `src/db/` loaders | `data/stage2/` | `docs/stage2_analysis/`, `docs/handovers/` |
| 3. Dashboard and AI assistant | `src/app.py`, `src/complaints.py`, `frontend/`, `chatbot_backend/` | Neon PostgreSQL | `docs/stage3_dashboard_chatbot/`, `chatbot_backend/README.md` |

All documents are listed in [docs/README.md](docs/README.md).

## Installation
```bash
git clone https://github.com/mina-sawiris/business-xray.git
cd business-xray
pip install -r requirements.txt

# 1. Database (PostgreSQL 16 in Docker)
cp .env.example .env                             # Windows: copy .env.example .env, then set the password
docker compose up -d
python -m src.data.load_postgres                 # creates schema + loads data/processed/*.csv
python -m src.data.validate_db                   # row counts, key integrity, join safety

# 2. Stage 2 results
#   run src/db/complaint_topics.sql in your database (creates and fills complaint_topics)
python src/db/load_review_analysis.py data/stage2/topics/reviews_with_problem_id.csv --apply
python -m src.db.load_stage2_delivery

# 3. Run the app
python -m uvicorn src.app:app --port 8000        # dashboard API on http://localhost:8000
npm --prefix frontend install
npm --prefix frontend run dev                    # dashboard (Vite dev server)
#   AI assistant on port 8001: see chatbot_backend/README.md

# 4. Tests
python -m pytest tests
python -m tests.complaints_cases_build --check
cd chatbot_backend && python -m unittest discover -s tests -t .
```
More detail: [docs/stage1_data_preparation/database_setup.md](docs/stage1_data_preparation/database_setup.md). Production uses `DATABASE_URL` (Neon) for the dashboard API and `AGENT_DATABASE_URL` (read-only `xray_agent` role) for the AI assistant.

## Project Structure
```
business-xray/
├── frontend/                          # React + Vite dashboard (Vercel service "frontend")
│   └── src/
│       ├── main.jsx                   # entry point
│       ├── App.jsx                    # page navigation and the purchase-year filter
│       ├── api.js                     # fetch helper for the dashboard API
│       ├── pages/
│       │   ├── CommerceOverview.jsx   # sales, monthly orders, leading categories
│       │   ├── Complaints.jsx         # complaint groups → topics → reviews
│       │   └── DeliveryAnalytics.jsx  # late deliveries, seller handoff, states
│       ├── components/
│       │   └── AiChat.jsx             # AI assistant panel
│       └── styles/
├── src/                               # dashboard API + data pipelines (Vercel service "backend")
│   ├── app.py                         # FastAPI: commerce, delivery, categories, reviews
│   ├── complaints.py                  # /api/complaints/* endpoints
│   ├── requirements.txt               # dependencies of the deployed API
│   ├── data/                          # Stage 1: audit → clean → load PostgreSQL → validate
│   ├── db/
│   │   ├── schema.sql                 # tables and dashboard views
│   │   ├── connection.py
│   │   ├── complaint_topics.sql       # Stage 2: creates and fills complaint_topics
│   │   ├── load_review_analysis.py    # Stage 2: review translations + topic per review
│   │   └── load_stage2_delivery.py    # Stage 2: order_delivery + delivery_summary
│   ├── analytics/
│   │   ├── metrics.py, queries.sql    # Stage 1 KPI definitions
│   │   └── stage2/                    # translation, sentiment, delivery-outcome scripts
│   └── agent/text_to_sql/             # SQL validator, schema context, access check
├── chatbot_backend/                   # AI assistant API (Vercel service "chatbot")
│   ├── app/                           # main.py, agent loop, prompts, tools, delivery tools
│   ├── sql/                           # Neon views and read-only role
│   └── tests/
├── data/
│   ├── raw/                           # original Olist CSVs (never modified)
│   ├── processed/                     # cleaned tables loaded into PostgreSQL
│   └── stage2/
│       ├── reviews/                   # English translations + hand-labelled sample
│       ├── sentiment/                 # model comparison and final test results
│       ├── topics/                    # BERTopic run: model, topic names, topic per review
│       ├── delivery/                  # on-time / late outcome per order
│       └── audit/                     # review text vs star-rating mismatch check
├── notebooks/
│   ├── 01_raw_vs_translated_reviews.ipynb
│   ├── 02_eda_and_kpis.ipynb
│   ├── 03_bertopic_trial_1000_reviews.ipynb
│   └── 04_bertopic_final.ipynb
├── docs/
│   ├── README.md                      # index of every document
│   ├── images/                        # architecture diagram, ERD
│   ├── stage1_data_preparation/
│   ├── stage2_analysis/
│   ├── stage3_dashboard_chatbot/
│   └── handovers/                     # each member's handover notes
├── tests/                             # data quality, delivery, SQL validator, complaint cases
├── docker-compose.yml                 # local PostgreSQL 16
├── requirements.txt                   # local development
├── vercel.json                        # deploys frontend, backend and chatbot
└── .env.example
```

## Team
- **Mina Sawiris**: integration; BERTopic complaint analysis, Neon database integration, web dashboard (backend and frontend), SQL agent database access, chatbot.
- **Heba Khattab**: data audit and cleaning; review translation (Azure AI Translator); hand-labelled sentiment sample; Customer Complaints page and API; agent domain guidelines and test cases.
- **Shahd Amgad**: EDA and KPI metrics; sentiment analysis; text-to-SQL engine and validator.
- **Neamat Hassan**: delivery-outcome and seller-handoff analysis, delivery loader and tests.
- **Youssef Ghaly**: database schema and loading; review/rating mismatch audit.
