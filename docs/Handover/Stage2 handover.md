# heba:
1- I needed to translate the reviews from portoguese to english. i created a python script to translate the data using azure AI translator API.<br>
2- I created a translator resource on azure and used its API endpoint and key to run the translation.<br>
3- the translated version of the reviews is saved in **data\stage2\reviews\translated_reviews.csv**<br>
4- this translated version has the same original columns with added columns for **review_comment_title_en, review_comment_message_en, translation_status.** <br>
5-the translation status has the values: translated, if there was text and was successfully translated, or empty if there was nothing to translate. <br>


please add your parts here
