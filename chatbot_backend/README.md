# Business X-Ray AI assistant (chatbot service)

This standalone FastAPI service accepts POST /chat with a message and optional history, page (complaints or delivery), filters and seller_id. It uses Azure OpenAI Chat Completions to call Neon reporting tools. The website's chat panel is `frontend/src/components/AiChat.jsx`. On Vercel this folder is the `chatbot` service, and `vercel.json` routes `/api/chat` to it.

## Neon setup

1. As the database owner, run sql/02_views.sql in the Neon SQL Editor. It reads public.order_reviews, public.complaint_topics and public.order_items. Both views retain diagnostic categories so analytical coverage can be measured.
2. As the owner, give the read-only xray_agent login SELECT on the two views and on the tables the delivery tools and `query_database` read: `GRANT SELECT ON public.v_problem_catalog, public.v_review_problems, public.orders, public.order_items, public.order_reviews, public.customers, public.sellers, public.products, public.order_payments, public.product_category_translation, public.geolocation, public.order_delivery, public.delivery_summary, public.complaint_topics TO xray_agent;`
3. Use the server-side AGENT_DATABASE_URL (the read-only xray_agent role) for all tools. A CHATBOT_DATABASE_URL, if set, takes precedence. Do not point it at the two-view role from sql/01_readonly_role.sql: with only the views, the delivery tools and `query_database` cannot read their tables.
4. Check the saved run in Neon:

~~~sql
SELECT COUNT(*) AS analyzed,
       COUNT(*) FILTER (WHERE is_unclassified) AS unclassified,
       COUNT(*) FILTER (
           WHERE problem_id >= 0 AND category NOT IN ('Unclassified', 'Needs splitting', 'No specific issue')
       ) AS named
FROM public.v_review_problems;
~~~

The saved run contains 10,723 analyzed comments, 3,315 unclassified and 4,636 named. Named rankings exclude mixed and nonspecific topics. The leading named category is Delivery with 2,186 comments. Date filters in this backend use review creation date.

## How the chatbot queries the database

The model never connects to the database itself. It calls tools, and the backend runs the SQL:

- **Fixed reporting tools** (`get_problem_summary`, `get_examples`, `get_trend`, `list_problems`) run SQL written in `app/tools.py`, with values passed as parameters. Dashboard filters are enforced in code for these tools (`page_reader` in `app/main.py`).
- **Delivery tools** (`delivery_overview`, `late_rate_by`, `seller_delivery_profile` in `app/delivery.py`) work out delivery problems from dates alone: an order is late when it reached the customer after its promised (estimated) date, whether or not anyone complained. Late rate is late / (late + on_time) from `order_delivery`; orders with no outcome are counted separately. `late_rate_by` breaks it down by month, customer state, seller state, route (seller state -> customer state), seller, category, number of sellers or handoff status, hides small groups and returns the overall numbers for comparison. `seller_delivery_profile` gives one seller's record: late rate, late handoffs and by how many days, whether their late deliveries followed a late handoff or happened on the carrier leg, their rank among sellers with 50+ delivered orders, and the marketplace numbers to compare with. The Delivery page opens the assistant with a ready question from a month, a state row or the handoff section. They use the page's year unless the model passes another one. They need SELECT on `order_delivery`, `orders`, `customers`, `order_items`, `sellers`, `products` and `order_reviews`.
- **`query_database`** runs one SELECT written by the model, for any question the fixed tools cannot answer (which sellers have a problem, sales, products, payments, customers, ...). The system prompt lists the approved tables (`app/schema.py`) with their live columns, so the model only sees tables the connected role can read. Each query is checked by `app/sql_validator.py` (sqlglot: one SELECT, approved tables only, no unknown functions), wrapped with a row limit and run read-only with a statement timeout. Database errors go back to the model so it can fix the query. The model is told to add the dashboard filters to its SQL; the website shows each query under the answer ("Show SQL").
- `query_database` is off in seller-scoped chats (`seller_id`), because a free query could read other sellers' data.

The security boundary is the database role: xray_agent must be read-only, with SELECT on the approved tables only. Check it from the repository root with `python -m src.agent.text_to_sql.check_access`.

## Local setup on Windows

In this folder, activate your virtual environment and run:

~~~cmd
python -m pip install -r requirements.txt
copy .env.example .env
~~~

Fill the server-side .env file:

| Key | Value |
|---|---|
| AGENT_DATABASE_URL | Existing pooled Neon URL for xray_agent |
| LLM_API_KEY | Key for your Azure Foundry resource |
| LLM_BASE_URL | https://business-xray-ai.services.ai.azure.com/openai/v1/ |
| LLM_MODEL | Actual deployment name, currently gpt-4.1-mini |
| ALLOWED_ORIGINS | Frontend origin if hosted separately. Local Vite origins are preconfigured. |

Start the backend with python -m uvicorn app.main:app --reload --port 8001 and open http://127.0.0.1:8001/docs. The Vite dev server sends `/api/chat` to port 8001 and the other `/api` routes to the dashboard API on 8000. In POST /chat, choose Try it out and send:

~~~json
{"message":"What is the largest named complaint category? Include its count and the total number of named complaints."}
~~~

Expect Delivery (2,186 out of 4,636) for the saved run. For hosting, place the same keys in the chatbot backend service environment. Keep credential values out of Git and React.

## Verification and scope

Run python -m unittest discover -s tests -t . from this directory. Tests cover the agent loop with a simulated model, SQL validation, query_database and ranking logic against SQLite fixtures, the delivery tools' filters and rates, and how database errors reach the model. To also check the delivery SQL against real numbers, set XRAY_TEST_DATABASE_URL to a Postgres loaded with the project data. Use the live smoke test above after configuring Azure and Neon.

The website's Complaints page uses this backend through `/api/chat` (see `vercel.json`). A seller ID supplied by a browser is a filter, not an authenticated identity.
