# heba:
1- I needed to translate the reviews from portoguese to english. i created a python script to translate the data using azure AI translator API.<br>
2- I created a translator resource on azure and used its API endpoint and key to run the translation.<br>
3- the translated version of the reviews is saved in **data\stage2\reviews\translated_reviews.csv**<br>
4- this translated version has the same original columns with added columns for **review_comment_title_en, review_comment_message_en, translation_status.** <br>
5-the translation status has the values: translated, if there was text and was successfully translated, or empty if there was nothing to translate. <br>


please add your parts here
# shahd:
1- I read Heba's English reviews and give each one a label: **positive, negative, mixed, or neutral/unclear**.<br>
2- I use ready-made models from Hugging Face. I did not train any model.<br>
3- I test 2 models: **cardiffnlp/twitter-roberta-base-sentiment-latest** and **nlptown/bert-base-multilingual-uncased-sentiment**. I pick the better one using Heba's 50 development labels.<br>
4- The models only give 3 scores (negative, neutral, positive). They have no "mixed". My code makes the 4 labels from these scores. If one part of a review is clearly good and another part is clearly bad, it is **mixed**.<br>
5- The model reads the English title and comment together. The stars are never given to the model.<br>
6- Only reviews with status `translated` are scored: **42,479**. Reviews with status `empty` (56,194) have no text, so they get no label.<br>
7- The code is in **src\analytics\stage2\score_sentiment.py**. The results will be saved in **data\stage2\sentiment\**.<br>

**Files I will make:**<br>
- `test_predictions.csv`: my labels for the 50 test reviews.<br>
- `review_sentiment.csv`: the label for every scored review.<br>
- `star_mismatches.csv`: good text with 1-2 stars, and bad text with 4-5 stars (for Youssef).<br>
- `evaluation.md`: the chosen model, accuracy, and example mistakes.<br>
**How to run:** `python src/analytics/stage2/score_sentiment.py <command>`<br>


**Results i will fill after compare:**<br>
- Chosen model: [.....]<br>
- Test accuracy: [.....]<br>
- Reviews scored: [.....]<br>

# neamat:
1- I compared the promised and actual delivery date of every order and marked each order as on_time, late or unknown. The script is **src\analytics\stage2\analyze_delivery.py**.<br>
2- late means the customer delivery date is after the estimated delivery date (dates are compared, not times). unknown means the order was not delivered or has no delivery date, and the column delivery_unknown_reason gives the cause.<br>
3- I checked the carrier pickup time against the item shipping deadline only for orders with one seller. The other orders get handoff_status unknown, and handoff_unknown_reason gives the cause.<br>
4- missing and inconsistent dates are flagged in the flag_* columns, has_date_issue and date_issues.<br>
5- the results are saved in **data\stage2\delivery\order_delivery.csv** (one row per order, 99,441 rows) and **data\stage2\delivery\delivery_summary.csv** (counts with denominators).<br>
6- main result: late delivery rate 6.77% (6,534 of 96,470 delivered orders with a delivery date). 2,971 orders have an unknown outcome.<br>
7- the loader **src\db\load_stage2_delivery.py** creates the tables order_delivery and delivery_summary and can run twice without duplicating orders. Run it with: python -m src.db.load_stage2_delivery<br>
8- details and key numbers are in **docs\stage2_delivery_handoff.md**.<br>