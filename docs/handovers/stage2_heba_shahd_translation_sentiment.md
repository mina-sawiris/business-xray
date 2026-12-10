# heba:
1- I needed to translate the reviews from portoguese to english. i created a python script to translate the data using azure AI translator API.<br>
2- I created a translator resource on azure and used its API endpoint and key to run the translation.<br>
3- the translated version of the reviews is saved in **data\stage2\reviews\translated_reviews.csv**<br>
4- this translated version has the same original columns with added columns for **review_comment_title_en, review_comment_message_en, translation_status.** <br>
5-the translation status has the values: `translated`, if there was text and was successfully translated, or `empty` if there was nothing to translate. <br>
6- i used the script **src/analytics/stage2/sample_reviews_for_labeling.py** to Picks 100 varied, written reviews from translated_reviews.csv for hand labeling. the samples chosen must have  translation_status == "translated", a written comment (not title-only), a min number of words, and no duplicate comment text. Star ratings are also balanced (1:22,2:14,3:20,4:20,5:24), Inside each star rating the sample is spread over short, medium and long comments.<br> 
7- the sampled records were saved to **data/stage2/reviews/_labeling/labeling_sheet.xlsx**. I went through all the 100 sample records and hand label them into four labels `(positive, negative, neutral, mixed)` based on the comments.<br>


# shahd:
1- I give each written review one label: **positive, negative, mixed, or neutral/unclear**. I also find reviews where the text and the stars disagree.<br>
2- I use a ready-made model: **cardiffnlp/twitter-roberta-base-sentiment-latest**. I did not train it. I also tested **nlptown/bert-base-multilingual-uncased-sentiment**, but it was worse.<br>
3- The model gives only 3 scores (negative, neutral, positive). My code makes the 4 labels. It splits each review into parts (sentences, and before words like "but" or "however"). If one part is clearly good and another is clearly bad, the label is **mixed**.<br>
4- The model reads the English title and comment together. Stars are never given to the model. Only reviews with status `translated` are scored (**42,479**). Reviews with status `empty` (56,194) get no label.<br>
5- Heba labeled 100 reviews. I split them 50 / 50 with a fixed seed (42): 50 **development** reviews to choose the model and settings, and 50 **test** reviews to check at the end. I saved my test predictions before opening the test answers.<br>
6- The model and settings are saved in **data\stage2\sentiment\frozen_config.json** (confidence 0.6, mixed threshold 0.15, sentence check on). They must not be changed.<br>

**Results:**<br>
- Development: Cardiff 38/50 (76%), macro-F1 0.656. NLP Town 32/50 (64%), macro-F1 0.510.<br>
- **Test: Cardiff 36/50 (72%), macro-F1 0.588.**<br>
- Test by label: positive 15 of 16, negative 15 of 21, mixed 6 of 10, neutral/unclear 0 of 3.<br>

**What to know:**<br>
- Good for positive and negative. Medium for mixed: it misses mild complaints and mild praise. Weak for neutral/unclear: only 3 examples, and most "neutral/unclear" labels are really low-confidence negative reviews.<br>
- The mixed count in the final data is probably too low. Do not treat "neutral/unclear" as "no opinion".<br>
- Only 50 + 50 labeled reviews were used, so all accuracy numbers are rough.<br>
- The model was trained on tweets, and it reads machine translations. Bad translations can give wrong labels.<br>

**Next improvement:** get 200+ more labeled reviews, especially mixed and neutral, then re-tune or fine-tune the model.<br>


