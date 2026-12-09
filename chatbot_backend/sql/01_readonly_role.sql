-- Run AFTER 02_views.sql, as your Neon owner role. (You can also create the role from the Neon
-- console and then run only the GRANT / ALTER ROLE lines.)
--
-- This role is the REAL security boundary of the chatbot: whatever the LLM writes, the database
-- only lets it read these two views.

CREATE ROLE chatbot_readonly LOGIN PASSWORD 'CHANGE_ME_TO_A_LONG_RANDOM_PASSWORD';

GRANT USAGE ON SCHEMA public TO chatbot_readonly;
GRANT SELECT ON v_review_problems, v_problem_catalog TO chatbot_readonly;

ALTER ROLE chatbot_readonly SET default_transaction_read_only = on;
ALTER ROLE chatbot_readonly SET statement_timeout = '8s';

-- Check (should return only the two views):
--   SELECT table_name, privilege_type FROM information_schema.role_table_grants
--   WHERE grantee = 'chatbot_readonly';
