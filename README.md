<div align="center">

# Business X-Ray

**See why customers are unhappy, not just that they are.**

Business X-Ray links what customers *say* in their reviews with what the order records *show*: dates, sellers, carriers and products. It puts the evidence in a dashboard and adds an AI assistant that answers business questions from the data.

[![Live demo](https://img.shields.io/badge/Live_demo-business--xray-1d4a3a?style=for-the-badge)](https://business-xray-1.vercel.app)
[![Docs](https://img.shields.io/badge/Docs-index-2b6a55?style=for-the-badge)](docs/README.md)

![React](https://img.shields.io/badge/React_19-20232a?logo=react&logoColor=61dafb)
![Vite](https://img.shields.io/badge/Vite-646cff?logo=vite&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_(Neon)-4169e1?logo=postgresql&logoColor=white)
![Azure OpenAI](https://img.shields.io/badge/Azure_OpenAI-gpt--4.1--mini-0078d4)
![BERTopic](https://img.shields.io/badge/NLP-BERTopic_·_RoBERTa-f7931e)
![Vercel](https://img.shields.io/badge/Deployed_on-Vercel-000000?logo=vercel&logoColor=white)

### 🔗 Live: [business-xray-1.vercel.app](https://business-xray-1.vercel.app/)

Graduation project · Digital Egypt Pioneers Initiative (DEPI) × AMIT

![Delivery analytics page](docs/images/dashboard_delivery.png)

</div>

## Contents
- [The problem](#the-problem)
- [What Business X-Ray does](#what-business-x-ray-does)
- [Key findings](#key-findings)
- [The dashboard](#the-dashboard)
- [How the system works](#how-the-system-works)
- [The AI assistant](#the-ai-assistant)
- [Database and ERD](#database-and-erd)
- [Architecture](#architecture)
- [Methods and results](#methods-and-results)
- [Dataset](#dataset)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Tests and quality checks](#tests-and-quality-checks)
- [Project structure](#project-structure)
- [Deployment](#deployment)
- [Limitations](#limitations)
- [Team](#team)

## The problem
Online marketplaces collect thousands of reviews, mostly free text, often in a language the analysts do not read. Order data (dates, sellers, deliveries) sits in other tables. Managers can see ratings drop, but not **what** customers complain about or **which** operational failure caused it.

On the Olist marketplace, 11.5% of reviews are 1 star. Orders delivered 8 or more days late average **1.70 stars**, against **4.29** for orders that arrived on time.

## What Business X-Ray does
| Step | What we built |
|---|---|
| **Clean data** | About 100k Olist orders in 9 tables, audited, cleaned with documented rules and loaded into PostgreSQL with every key and foreign key checked |
| **Understand the text** | Portuguese reviews translated to English (Azure AI Translator); sentiment labels for 42,479 written reviews; 10,723 written 1-2 star reviews grouped into 100 complaint topics with BERTopic, named by hand and grouped into categories |
| **Measure operations** | A delivery outcome for every order (on time, late or unknown) from promised vs actual delivery dates, plus whether the seller handed the order to the carrier after its deadline |
| **Show the evidence** | A web dashboard with three pages: Commerce overview, Customer complaints (category → topic → the original reviews) and Delivery analytics |
| **Answer questions** | An AI assistant on the Complaints and Delivery pages. It answers from the database with tools and read-only SQL, and states the numbers and their base |

## Key findings
- **Delivery is the largest named complaint category**: 2,186 complaints, 84.9% of them 1 star. Where the delivery outcome is known, 62% of these orders really arrived after the promised date.
- **Late orders drive complaints**: 33% of named complaints (with a known delivery outcome) came from late orders, while only **6.8%** of all delivered orders were late (6,534 of 96,470).
- **Longer delays cost more stars**: average rating falls from 4.29 (on time or early) to 3.29 (1-3 days late), 2.10 (4-7 days) and 1.70 (8+ days).
- **Seller or carrier?** Orders the seller handed over late were **3.8× as likely** to arrive late (20.9% vs 5.4%). But 72.1% of late deliveries were handed over on time, so most of the delay happens after the carrier takes the order.
- **Where and when**: the late rate peaked for March 2018 purchases (19%, 1,328 of 7,003 orders). Alagoas (AL) has the highest late rate among customer states (21.4%).

## The dashboard
**Live:** [Commerce overview](https://business-xray-1.vercel.app/#overview) · [Customer complaints](https://business-xray-1.vercel.app/#complaints) · [Delivery analytics](https://business-xray-1.vercel.app/#delivery)

| Page | What you can do |
|---|---|
| **Commerce overview** | Sales, orders and average order value by purchase year; monthly orders; leading categories |
| **Customer complaints** | Filter 1-2 star reviews by year, rating, delivery outcome and state; open a category, pick a topic, read the translated reviews; see what share of the reviews the analysis covers |
| **Delivery analytics** | Late rate and delay, monthly trend, seller vs carrier delay, rating by delay, late rate by customer state, category performance, reviews from late orders. "Ask AI" buttons open the assistant with a ready question |

<table>
<tr>
<td width="50%"><img src="docs/images/dashboard_complaints.png" alt="Customer complaints page"></td>
<td width="50%"><img src="docs/images/dashboard_overview.png" alt="Commerce overview page"></td>
</tr>
<tr>
<td align="center">Customer complaints</td>
<td align="center">Commerce overview</td>
</tr>
</table>

## How the system works
The whole product runs on **one domain on Vercel**. Vercel sends each request to one of three services, and both API services read from the same **Neon PostgreSQL** database, each with its own database user.

```mermaid
flowchart TB
    U["User's browser"] -->|"business-xray-1.vercel.app"| V{"Vercel routing<br/>vercel.json"}
    V -->|"/api/chat"| CB["chatbot service<br/>FastAPI · chatbot_backend/"]
    V -->|"/api/*"| BE["backend service<br/>FastAPI · src/app.py"]
    V -->|"everything else"| FE["frontend service<br/>React 19 + Vite build"]
    FE -.->|"the page calls /api/... on the same domain"| V
    BE -->|"DATABASE_URL · neondb_owner<br/>fixed, parametrized queries"| DB[("Neon PostgreSQL")]
    CB -->|"AGENT_DATABASE_URL · xray_agent<br/>read-only session, 8 s timeout"| DB
    CB <-->|"prompt, tool calls, answer"| AI["Azure OpenAI<br/>gpt-4.1-mini"]
    L["Loaders run by the team<br/>src/data · src/db"] -->|"neondb_owner<br/>create tables, load data"| DB
```

### Frontend: React + Vite (`frontend/`)
- A single-page app with three pages picked by the URL hash: `#overview`, `#complaints`, `#delivery` (`App.jsx` → `pages/`).
- Each page reads JSON from the dashboard API with `api.js` (same domain, so no CORS setup). The year and complaint filters go into the query string.
- `components/AiChat.jsx` is the assistant panel. It posts the question, the chat history, the page name and the page filters to `/api/chat`. The "Investigate with AI" and "Ask AI" buttons open it with a ready question through a browser event (`xray:investigate`).
- Vite builds static files, and Vercel serves them.

### Backend: FastAPI (`src/`)
Read-only `GET` endpoints. FastAPI checks every parameter (year range, allowed values), and the SQL uses bound parameters, never pasted text.

| Endpoint | Returns | Page |
|---|---|---|
| `/api/years` | Purchase years for the filter | Overview, Delivery |
| `/api/commerce`, `/api/orders/monthly` | Sales, orders, average order value, monthly orders | Overview |
| `/api/categories/performance` | Orders, late rate and rating per category | Overview, Delivery |
| `/api/delivery` | Late rate, delays, handoff, monthly trend, rating by delay, states | Delivery |
| `/api/reviews/examples` | Translated reviews from late orders | Delivery |
| `/api/complaints/filters`, `/summary`, `/categories`, `/topics`, `/trend`, `/reviews` | Complaint funnel, categories, topics, trend and the original reviews | Complaints |

### Database: Neon PostgreSQL, two users
| User | Can do | Used by |
|---|---|---|
| `neondb_owner` | Owns every table and view: create, load, change | The data loaders and SQL scripts; the dashboard API (`DATABASE_URL`), which only runs fixed queries |
| `xray_agent` | `SELECT` only, on the approved tables and views | The AI assistant (`AGENT_DATABASE_URL`). Its sessions are also opened read-only |

The assistant is the only part where a model writes SQL, so it gets a user that cannot change anything. Even a bad or tricked query can only read.

### One request from start to finish
**Dashboard:** the user picks 2018 on the Delivery page → React calls `/api/delivery?year=2018` → Vercel sends it to the backend service → FastAPI checks the year and queries `order_delivery` as `neondb_owner` → JSON → React draws the cards and charts.

**AI assistant:** the user clicks "Ask AI" on a state row → the panel opens with the question → `POST /api/chat` with the page (`delivery`) and the filters → Vercel sends it to the chatbot service → it builds the system prompt (rules, page focus, live table list) and calls gpt-4.1-mini → the model asks for a tool such as `late_rate_by` → the service runs the SQL as `xray_agent` and returns the rows to the model → the model writes the answer with its numbers and their base → the panel shows it.

## The AI assistant
![AI assistant answering a delivery question](docs/images/ai_assistant.png)

The assistant (`chatbot_backend/`) is a separate FastAPI service using **Azure OpenAI gpt-4.1-mini**. The model never connects to the database. It chooses tools, and the backend runs the SQL and returns the rows.

```mermaid
sequenceDiagram
    actor U as User
    participant P as Chat panel (React)
    participant B as Assistant API (FastAPI)
    participant M as gpt-4.1-mini
    participant D as PostgreSQL (read-only role)
    U->>P: question
    P->>B: POST /api/chat (question, page, filters)
    loop up to 6 steps
        B->>M: system prompt + history + tool list
        M-->>B: tool call, e.g. late_rate_by(dimension="route")
        B->>D: parametrized or validated SELECT
        D-->>B: rows
    end
    M-->>B: answer with numbers and their base
    B-->>P: answer (+ the SQL it ran)
```

| Tool | Answers |
|---|---|
| `get_problem_summary`, `list_problems`, `get_trend`, `get_examples` | Complaint categories and topics, their trend over time, and example reviews |
| `delivery_overview` | Late rate, delays and seller handoff for a period or filter |
| `late_rate_by` | Late rate by month, customer state, seller state, route, seller, category or handoff status; small groups are hidden |
| `seller_delivery_profile` | One seller's record: late rate, late handoffs, rank among sellers, comparison with the marketplace |
| `query_database` | Any other data question: the model writes one SELECT |

**Safety by design**
- Lateness is judged only from dates (promised vs actual), never from what customers wrote.
- Every model-written query passes a `sqlglot` validator: one SELECT, approved tables only, no unknown functions. It runs with a row limit and a statement timeout.
- The service connects as `xray_agent`, a database role that can only read. Even a bad query cannot change data.
- Page filters are applied in code for the fixed tools. Free queries are turned off in seller-scoped chats.
- The question, history and tool output sizes are capped, and requests are rate limited.

More detail: [chatbot_backend/README.md](chatbot_backend/README.md).

## Database and ERD
Nine cleaned Olist tables (Stage 1) plus the Stage 2 results: `order_delivery` (one row per order), `delivery_summary`, `complaint_topics`, and the translation and topic columns added to `order_reviews`. Solid lines are enforced foreign keys. Dotted lines join on the zip prefix without a foreign key, because some prefixes have no geolocation row.

```mermaid
erDiagram
    customers ||--o{ orders : "places"
    orders ||--o{ order_items : "contains"
    orders ||--o{ order_payments : "paid by"
    orders ||--o| order_reviews : "reviewed in"
    orders ||--|| order_delivery : "delivery outcome"
    products ||--o{ order_items : "sold as"
    sellers ||--o{ order_items : "ships"
    product_category_translation ||--o{ products : "names category"
    complaint_topics |o--o{ order_reviews : "topic of"
    geolocation |o..o{ customers : "zip prefix"
    geolocation |o..o{ sellers : "zip prefix"
    customers {
        text customer_id PK
        text customer_unique_id
        varchar customer_zip_code_prefix
        text customer_city
        char customer_state
    }
    orders {
        text order_id PK
        text customer_id FK
        text order_status
        timestamp order_purchase_timestamp
        timestamp order_approved_at
        timestamp order_delivered_carrier_date
        timestamp order_delivered_customer_date
        timestamp order_estimated_delivery_date
        boolean flag_carrier_before_approval
        boolean flag_delivery_before_carrier
        boolean flag_delivered_missing_customer_date
        boolean flag_delivered_missing_carrier_date
        boolean flag_undelivered_has_customer_date
        boolean has_timestamp_issue
    }
    order_items {
        text order_id PK,FK
        integer order_item_id PK
        text product_id FK
        text seller_id FK
        timestamp shipping_limit_date
        numeric price
        numeric freight_value
        boolean flag_shipping_limit_outlier
    }
    order_payments {
        text order_id PK,FK
        integer payment_sequential PK
        text payment_type
        integer payment_installments
        numeric payment_value
        boolean flag_invalid_payment
    }
    order_reviews {
        text order_id PK,FK
        text review_id
        smallint review_score
        text review_comment_title
        text review_comment_message
        timestamp review_creation_date
        timestamp review_answer_timestamp
        boolean has_comment
        boolean flag_review_before_purchase
        text review_comment_title_en
        text review_comment_message_en
        text translation_status
        integer source_row
        text analysis_status
        integer problem_id FK
        double topic_probability
    }
    products {
        text product_id PK
        text product_category_name FK
        text product_category_name_english
        numeric product_name_length
        numeric product_description_length
        numeric product_photos_qty
        numeric product_weight_g
        numeric product_length_cm
        numeric product_height_cm
        numeric product_width_cm
        boolean flag_missing_dimensions
    }
    product_category_translation {
        text product_category_name PK
        text product_category_name_english
    }
    sellers {
        text seller_id PK
        varchar seller_zip_code_prefix
        text seller_city
        char seller_state
    }
    geolocation {
        varchar geolocation_zip_code_prefix PK
        double geolocation_lat
        double geolocation_lng
        text geolocation_city
        char geolocation_state
        integer n_points
    }
    order_delivery {
        text order_id PK,FK
        text order_status
        char purchase_month
        timestamp order_purchase_timestamp
        timestamp order_delivered_carrier_date
        timestamp order_delivered_customer_date
        timestamp order_estimated_delivery_date
        text delivery_outcome
        text delivery_unknown_reason
        integer delay_days
        text delay_bucket
        numeric days_to_deliver
        smallint n_sellers
        timestamp shipping_limit_date
        text handoff_status
        text handoff_unknown_reason
        numeric handoff_delay_days
        boolean flag_delivered_no_customer_date
        boolean flag_delivered_no_carrier_date
        boolean flag_not_delivered_has_customer_date
        boolean flag_delivery_before_carrier
        boolean flag_carrier_before_approval
        boolean flag_carrier_before_purchase
        boolean flag_delivery_before_approval
        boolean flag_deadline_outlier
        boolean has_date_issue
        text date_issues
    }
    delivery_summary {
        text section PK
        text metric PK
        integer orders
        integer denominator
        double share
        text definition
    }
    complaint_topics {
        integer problem_id PK
        text problem_name
        text category
        text bertopic_keywords
        integer n_negative_comments
        numeric pct_of_negative_comments
        numeric pct_of_classified_comments
        numeric avg_score
        numeric pct_1_star
        text sample_reviews
    }
```

**Views**

| View | Built from | What it gives |
|---|---|---|
| `order_metrics` | `orders`, `order_items`, `order_reviews` | One row per order: sale flag, item value, freight, review score, delay and delivery days (dashboard API) |
| `dashboard_kpis` | `order_metrics` | The six Stage 1 KPI cards |
| `v_problem_catalog` | `complaint_topics` | Topic names and categories (AI assistant) |
| `v_review_problems` | `order_reviews`, `complaint_topics`, `order_items` | Each review with its topic, date, score and seller (AI assistant) |

Column meanings: [data dictionary](docs/stage1_data_preparation/data_dictionary.md). Stage 1 ERD notes and safe joins: [erd.md](docs/stage1_data_preparation/erd.md).

## Architecture
```mermaid
flowchart LR
    subgraph S1["Stage 1 · Data preparation"]
        RAW[("Olist raw CSVs<br/>9 tables")] --> PIPE["audit → clean → validate<br/>src/data"]
    end
    subgraph S2["Stage 2 · Analysis"]
        TR["Translation<br/>Azure AI Translator"] --> SENT["Sentiment<br/>Cardiff RoBERTa"]
        TR --> TOP["Complaint topics<br/>BERTopic"]
        DEL["Delivery outcomes<br/>promised vs actual dates"]
    end
    subgraph S3["Stage 3 · Product"]
        API["Dashboard API<br/>FastAPI · src/"]
        WEB["React dashboard<br/>frontend/"]
        BOT["AI assistant API<br/>FastAPI · chatbot_backend/"]
        LLM["Azure OpenAI<br/>gpt-4.1-mini"]
    end
    PIPE --> DB[("PostgreSQL<br/>Neon")]
    PIPE --> TR
    PIPE --> DEL
    TOP --> DB
    DEL --> DB
    DB --> API --> WEB
    WEB -->|"/api/chat"| BOT
    BOT <--> LLM
    BOT -->|"read-only SQL"| DB
```

| Part | Where | Role |
|---|---|---|
| Data pipeline | `src/data/` | Audits the raw CSVs, applies the [cleaning rules](docs/stage1_data_preparation/cleaning_rules.md), writes `data/processed/`, loads PostgreSQL and validates counts and keys |
| Analysis | `src/analytics/stage2/`, `notebooks/` | Translation, sentiment scoring, BERTopic complaint topics, delivery outcomes |
| Database | Neon (production), PostgreSQL 16 in Docker (local) | Stage 1 tables and views, `complaint_topics`, topic per review, `order_delivery`, `delivery_summary` |
| Dashboard API | `src/app.py`, `src/complaints.py` | Read-only `GET /api/...` endpoints with year, rating, delivery and state filters |
| Frontend | `frontend/src/pages/`, `frontend/src/components/AiChat.jsx` | The three pages and the assistant panel |
| AI assistant | `chatbot_backend/` | Agent loop, prompts, tools, SQL validator |

## Methods and results
| Experiment | Setting | Result |
|---|---|---|
| Sentiment model selection | `cardiffnlp/twitter-roberta-base-sentiment-latest` vs `nlptown/bert-base-multilingual-uncased-sentiment` on 50 hand-labelled development reviews | Cardiff 76% accuracy / macro-F1 0.656; NLP Town 64% / 0.510 → **Cardiff chosen** |
| Sentiment final test | Frozen Cardiff configuration (confidence 0.6, mixed threshold 0.15, sentence split), 50 held-out hand-labelled reviews | **72% accuracy, macro-F1 0.588** (positive 15/16, negative 15/21, mixed 6/10, neutral 0/3) |
| Complaint topic modelling | BERTopic, `all-MiniLM-L6-v2`, UMAP + HDBSCAN, min cluster size 20, seed 42, on 10,723 written 1-2 star reviews | 100 topics; 4,636 reviews (43.2%) in named complaints, 3,315 (30.9%) unclassified; Delivery is the largest category (2,186) |
| Delivery outcomes | Delivered date vs estimated date (compared by date), 96,470 delivered orders | Late rate **6.77%** (6,534 orders) |
| Seller handoff | Carrier pickup vs shipping deadline, single-seller orders | Late delivery 20.93% after a late handoff vs 5.44% after an on-time one |
| Delay vs rating | Average review score by delay bucket | 8+ days late: 1.70 stars vs 4.29 on time or early |

Every stage has its code, data and documents in one place:

| Stage | Code | Data | Documents |
|---|---|---|---|
| 1. Data preparation | `src/data/`, `src/db/schema.sql`, `notebooks/02_eda_and_kpis.ipynb` | `data/raw/` → `data/processed/` | [`docs/stage1_data_preparation/`](docs/stage1_data_preparation) |
| 2. Analysis | `src/analytics/stage2/`, `notebooks/03-04_bertopic_*`, `src/db/` loaders | `data/stage2/` | [`docs/stage2_analysis/`](docs/stage2_analysis), [`docs/handovers/`](docs/handovers) |
| 3. Dashboard and AI assistant | `src/app.py`, `src/complaints.py`, `frontend/`, `chatbot_backend/` | Neon PostgreSQL | [`docs/stage3_dashboard_chatbot/`](docs/stage3_dashboard_chatbot) |

All documents are listed in [docs/README.md](docs/README.md).

## Dataset
**[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)** (Kaggle)

- About 100k orders from a Brazilian marketplace, September 2016 to October 2018, in 9 linked tables: orders (99,441), order items (112,650), payments (103,886), reviews (98,673), customers (99,441), sellers (3,095), products (32,951), category translation and geolocation.
- Reviews have a 1-5 star score and an optional comment in Portuguese (41.3% have text).
- **Why this dataset:** it is one of the few public datasets where customer feedback can be joined to the operational record of the same order (purchase, carrier and delivery dates, estimated delivery, seller, product). Root-cause analysis needs that join.
- Data quality and how it was handled: [dataset quality overview](docs/stage1_data_preparation/dataset_quality_overview.md), [cleaning rules](docs/stage1_data_preparation/cleaning_rules.md), [data dictionary](docs/stage1_data_preparation/data_dictionary.md), [ERD](docs/stage1_data_preparation/erd.md).

## Tech stack
| Layer | Tools |
|---|---|
| Frontend | React 19, Vite 8, oxlint |
| Dashboard API | Python 3.12, FastAPI, Uvicorn, SQLAlchemy, psycopg2, pandas |
| AI assistant | Azure OpenAI gpt-4.1-mini (OpenAI SDK), tool calling, sqlglot SQL validation |
| NLP | Azure AI Translator; `cardiffnlp/twitter-roberta-base-sentiment-latest`; BERTopic 0.17 + sentence-transformers `all-MiniLM-L6-v2` + UMAP + HDBSCAN |
| Database | PostgreSQL 16 (Docker, local), Neon serverless PostgreSQL (production) |
| Deployment | Vercel: three services from `vercel.json` |
| Analysis and testing | Jupyter, plotly, matplotlib, pytest, unittest |

## Getting started
**Requirements:** Python 3.12, Node.js 20.19+, Docker (or a local PostgreSQL 16).

```bash
git clone https://github.com/mina-sawiris/business-xray.git
cd business-xray
pip install -r requirements.txt

# 1. Database (PostgreSQL 16 in Docker)
cp .env.example .env                             # Windows: copy .env.example .env, then set the password
docker compose up -d
python -m src.data.load_postgres                 # creates the schema and loads data/processed/*.csv
python -m src.data.validate_db                   # row counts, key integrity, join safety

# 2. Stage 2 results
#    run src/db/complaint_topics.sql in your database (creates and fills complaint_topics)
python src/db/load_review_analysis.py data/stage2/topics/reviews_with_problem_id.csv --apply
python -m src.db.load_stage2_delivery

# 3. Run the app
python -m uvicorn src.app:app --port 8000        # dashboard API
npm --prefix frontend install
npm --prefix frontend run dev                    # dashboard on http://localhost:5173
```

The AI assistant runs on port 8001 with its own `.env` (database URL and Azure OpenAI key). The Vite dev server sends `/api/chat` to it. Setup: [chatbot_backend/README.md](chatbot_backend/README.md). More on the database: [database setup](docs/stage1_data_preparation/database_setup.md).

## Tests and quality checks
```bash
python -m pytest tests                           # data quality, delivery outcomes, SQL validator
python -m tests.complaints_cases_build --check   # 26 complaint questions with SQL-verified answers
cd chatbot_backend && python -m unittest discover -s tests -t .
```

| Check | What it guards |
|---|---|
| `tests/` (37 tests) | Database integrity, SQL cards match the pandas KPIs, delivery outcome rules, SQL validator blocks unsafe queries |
| Complaint test cases (26) | Expected answers computed with SQL, including a prompt-injection case; fails if the database drifts |
| `chatbot_backend/tests` (54 tests) | Agent loop with a simulated model, SQL validation, tool logic, delivery tool rates, database errors |
| `python -m src.data.validate_db` | Row counts, keys and join safety after loading |
| `npm --prefix frontend run lint` | oxlint on the React code |

## Project structure
```
business-xray/
├── frontend/                          # React + Vite dashboard (Vercel service "frontend")
│   └── src/
│       ├── App.jsx                    # page navigation and the purchase-year filter
│       ├── api.js                     # fetch helper for the dashboard API
│       ├── pages/                     # CommerceOverview · Complaints · DeliveryAnalytics
│       ├── components/AiChat.jsx      # AI assistant panel
│       └── styles/
├── src/                               # dashboard API + data pipelines (Vercel service "backend")
│   ├── app.py                         # FastAPI: commerce, delivery, categories, reviews
│   ├── complaints.py                  # /api/complaints/* endpoints
│   ├── data/                          # Stage 1: audit → clean → load → validate
│   ├── db/                            # schema, connection, Stage 2 loaders and SQL
│   ├── analytics/                     # Stage 1 KPIs; stage2/ translation, sentiment, delivery
│   └── agent/text_to_sql/             # SQL validator, schema context, access check
├── chatbot_backend/                   # AI assistant API (Vercel service "chatbot")
│   ├── app/                           # agent loop, prompts, tools, delivery tools, validator
│   ├── sql/                           # Neon views and read-only role
│   └── tests/
├── data/
│   ├── raw/                           # original Olist CSVs (never modified)
│   ├── processed/                     # cleaned tables loaded into PostgreSQL
│   └── stage2/                        # reviews · sentiment · topics · delivery · audit
├── notebooks/                         # 01 raw vs translated · 02 EDA and KPIs · 03-04 BERTopic
├── docs/                              # by stage, plus handovers and images (index: docs/README.md)
├── tests/                             # data quality, delivery, SQL validator, complaint cases
├── docker-compose.yml                 # local PostgreSQL 16
├── requirements.txt                   # local development
└── vercel.json                        # deploys frontend, backend and chatbot
```

## Deployment
`vercel.json` deploys three services from one repository:

| Service | Folder | Routes | Environment |
|---|---|---|---|
| `frontend` | `frontend/` | everything else | none |
| `backend` | `src/` (`app:app`) | `/api/*` | `DATABASE_URL` (Neon, `neondb_owner`) |
| `chatbot` | `chatbot_backend/` (`app.main:app`) | `/api/chat` | `AGENT_DATABASE_URL` (Neon, `xray_agent`), `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` |

Every push to GitHub builds the three services: `main` goes to production, other branches get a preview URL. Credentials live only in the Vercel environment and in local `.env` files, which Git ignores.

## Limitations
- Reviews were machine-translated, and topics were grouped by text similarity, so complaint counts are approximate. 43.2% of analysed reviews fall in a named complaint; the rest are unclassified or too general to name.
- The sentiment test set is small (50 reviews), so its accuracy has a wide margin.
- Seller handoff can only be checked for orders with one seller.
- The assistant can make mistakes. It shows its numbers with their base and the SQL it ran so they can be checked on the dashboard.

## Team
| Member | Contribution |
|---|---|
| **Mina Sawiris** | Integration; BERTopic complaint analysis; Neon database integration; web dashboard (backend and frontend); SQL agent database access; AI assistant |
| **Heba Khattab** | Data audit and cleaning; review translation (Azure AI Translator); hand-labelled sentiment sample; Customer Complaints page and API; agent domain guidelines and test cases |
| **Shahd Amgad** | EDA and KPI metrics; sentiment analysis; text-to-SQL engine and validator |
| **Neamat Hassan** | Delivery-outcome and seller-handoff analysis; delivery loader and tests |
| **Youssef Ghaly** | Database schema and loading; review/rating mismatch audit |
