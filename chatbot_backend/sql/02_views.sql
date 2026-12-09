BEGIN;

CREATE OR REPLACE VIEW public.v_problem_catalog AS
SELECT
    CAST(p.problem_id AS integer) AS problem_id,
    p.problem_name,
    p.category
FROM public.complaint_topics p;
CREATE OR REPLACE VIEW public.v_review_problems AS
WITH single_seller_orders AS (
    -- Orders with several sellers cannot be attributed to one seller, so they get no seller_id.
    SELECT order_id, MIN(seller_id) AS seller_id
    FROM public.order_items
    GROUP BY order_id
    HAVING COUNT(DISTINCT seller_id) = 1
)
SELECT
    r.review_id,
    r.order_id,
    s.seller_id,
    CAST(r.review_creation_date AS date)                                   AS review_date,
    CAST(date_trunc('month', CAST(r.review_creation_date AS timestamp)) AS date) AS review_month,
    CAST(r.review_score AS integer)                                        AS score,
    r.review_comment_message_en                                            AS text,
    r.topic_probability,
    CAST(r.problem_id AS integer)                                          AS problem_id,
    COALESCE(p.problem_name, CASE WHEN CAST(r.problem_id AS integer) = -1 THEN 'Unclassified' END) AS problem_name,
    COALESCE(p.category,     CASE WHEN CAST(r.problem_id AS integer) = -1 THEN 'Unclassified' END) AS category,
    (CAST(r.problem_id AS integer) = -1)                                   AS is_unclassified
FROM public.order_reviews r
LEFT JOIN public.complaint_topics p              ON CAST(p.problem_id AS integer) = CAST(r.problem_id AS integer)
LEFT JOIN single_seller_orders s  ON s.order_id = r.order_id
WHERE r.review_score IN (1, 2) AND r.analysis_status = 'analyzed'
  AND r.problem_id IS NOT NULL;

COMMIT;
