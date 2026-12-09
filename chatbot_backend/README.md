# Business X-Ray complaints chatbot

This standalone FastAPI service accepts POST /chat with a message and optional history and seller_id. It uses Azure OpenAI Chat Completions to call Neon reporting tools. The React component in frontend_example illustrates the request contract. The existing website and its Vercel entry point are separate.

## Neon setup

1. As the database owner, run sql/02_views.sql in the Neon SQL Editor. It reads public.order_reviews, public.complaint_topics and public.order_items. Both views retain diagnostic categories so analytical coverage can be measured.
2. For a new chatbot login, follow sql/01_readonly_role.sql after creating the views. Replace the placeholder password before executing the script. If chatbot_readonly already exists, skip CREATE ROLE. The custom SQL tool assumes its login can read only the two reporting views. Keep the existing dashboard and agent connection settings separate.
3. In Neon Connect, select the correct branch, database and chatbot_readonly role. Copy its pooled connection URL including SSL settings.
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

## Local setup on Windows

In this folder, activate your virtual environment and run:

~~~cmd
python -m pip install -r requirements.txt
copy .env.example .env
~~~

Fill the server-side .env file:

| Key | Value |
|---|---|
| CHATBOT_DATABASE_URL | Pooled Neon URL for the two-view read-only login |
| LLM_API_KEY | Key for your Azure Foundry resource |
| LLM_BASE_URL | https://business-xray-ai.services.ai.azure.com/openai/v1/ |
| LLM_MODEL | Actual deployment name, currently gpt-4.1-mini |
| ALLOWED_ORIGINS | Frontend origin if hosted separately. Local Vite origins are preconfigured. |

Start the backend with python -m uvicorn app.main:app --reload and open http://127.0.0.1:8000/docs. In POST /chat, choose Try it out and send:

~~~json
{"message":"What is the largest named complaint category? Include its count and the total number of named complaints."}
~~~

Expect Delivery (2,186 out of 4,636) for the saved run. For hosting, place the same keys in the chatbot backend service environment. Keep credential values out of Git and React.

## Verification and scope

Run python -m unittest discover -s tests -t . from this directory. Tests cover the agent loop with a simulated model, query validation, and ranking logic against SQLite fixtures. Use the live smoke test above after configuring Azure and Neon.

This branch supplies the complaints backend and a sample client. Website integration, hosted web search and delivery-specific tools are separate work. A seller ID supplied by a browser is a filter, not an authenticated identity.
