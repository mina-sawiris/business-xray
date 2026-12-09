# Business X-Ray complaints chatbot

This standalone FastAPI service accepts POST /chat with a message and optional history and seller_id. It uses Azure OpenAI Chat Completions to call Neon reporting tools. The React component in frontend_example illustrates the request contract. The existing website and its Vercel entry point are separate.

## Neon setup

1. As the database owner, run sql/02_views.sql in the Neon SQL Editor. It reads public.order_reviews, public.complaint_topics and public.order_items. Both views retain diagnostic categories so analytical coverage can be measured.
2. With the existing xray_agent login, run the following as the view owner: `GRANT SELECT ON public.v_problem_catalog, public.v_review_problems TO xray_agent;`
3. Reuse the server-side AGENT_DATABASE_URL for the fixed reporting tools. Optionally, a separate CHATBOT_DATABASE_URL for the restricted two-view role from sql/01_readonly_role.sql takes precedence and enables model-written SQL outside seller-scoped chats.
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
| AGENT_DATABASE_URL | Existing pooled Neon URL for xray_agent |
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
