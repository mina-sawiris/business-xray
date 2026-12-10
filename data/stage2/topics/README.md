# BERTopic

IMPORTANT: problem_id values belong to THIS run only. If you re-run the notebook the ids
can change and the names you wrote in problems_for_editing.xlsx will no longer match.
Name the problems, load them into the database, and do not re-run unless you redo the names.

## reviews_with_problem_id.csv
Same rows, same order as the input file (98673 rows). Original columns are unchanged. New columns:
- source_row: original position of the row in the input file (0-based).
- analysis_status: analyzed / excluded_empty / excluded_not_translated / excluded_no_score /
  excluded_score_above_max / excluded_too_short.
- problem_id: problem (topic) id. -1 = analyzed but Unclassified (BERTopic outlier). Empty = not analyzed.
- topic_probability: confidence of the topic assignment (empty if not analyzed). Low values = weak assignment.

## problems_for_editing.xlsx / problems_clean.csv
One row per problem_id (the file also has a row for -1 = Unclassified).
- problem_name, category: empty on purpose, you fill them in.
- bertopic_keywords: automatic keywords, for reference only.
- n_negative_comments: number of analyzed comments in the problem.
- pct_of_negative_comments: share of all analyzed comments (including Unclassified).
- pct_of_classified_comments: share of comments that got a real problem (excluding Unclassified).
- avg_score, pct_1_star: average rating and share of 1-star reviews in the problem.
- sample_reviews (xlsx only): 10 reviews, 5 closest to the topic center + 5 random.
These numbers are a snapshot of this run. Prefer computing them with SQL from the reviews table if the data changes.

## problem_monthly_counts.csv
Comments per problem per month (by review creation date) and the monthly total of analyzed comments.

## Other files
embeddings.npy + embeddings_source_rows.npy (vectors and the source_row of each), bertopic_model (saved model),
run_config.json (settings, counts, library versions).

## Not covered here
Low-score reviews with no comment text (3656 of them) are kept but have no problem_id.
