# heba:
1- I needed to translate the reviews from portoguese to english. i created a python script to translate the data using azure AI translator API.<br>
2- I created a translator resource on azure and used its API endpoint and key to run the translation.<br>
3- the translated version of the reviews is saved in **data\stage2\reviews\translated_reviews.csv**<br>
4- this translated version has the same original columns with added columns for **review_comment_title_en, review_comment_message_en, translation_status.** <br>
5-the translation status has the values: `translated`, if there was text and was successfully translated, or `empty` if there was nothing to translate. <br>
6- i used the script **src/analytics/stage2/sample_reviews_for_labeling.py** to Picks 100 varied, written reviews from translated_reviews.csv for hand labeling. the samples chosen must have  translation_status == "translated", a written comment (not title-only), a min number of words, and no duplicate comment text. Star ratings are also balanced (1:22,2:14,3:20,4:20,5:24), Inside each star rating the sample is spread over short, medium and long comments.<br> 
7- the sampled records were saved to **data/stage2/reviews/_labeling/labeling_sheet.xlsx**. I went through all the 100 sample records and hand label them into four labels `(positive, negative, neutral, mixed)` based on the comments.<br>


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

