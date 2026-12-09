-- Run this in the Neon SQL editor and send me the result if the views in 02_views.sql
-- do not match your tables. It lists every table/column and its type.
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;
