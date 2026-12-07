-- Business X-Ray | One- and two-star BERTopic analysis
-- Run the whole script in the Neon SQL Editor on the intended branch.
-- The catalog contains the 101 rows from Complaint_Topics_Final.xlsx.
-- Its counts, percentages, and samples describe this saved analysis run.
BEGIN;
SET LOCAL standard_conforming_strings = on;

CREATE TABLE IF NOT EXISTS public.complaint_topics (
    problem_id                  integer PRIMARY KEY CHECK (problem_id >= -1),
    problem_name                text NOT NULL,
    category                    text NOT NULL,
    bertopic_keywords           text,
    n_negative_comments         integer NOT NULL CHECK (n_negative_comments >= 0),
    pct_of_negative_comments    numeric CHECK (pct_of_negative_comments BETWEEN 0 AND 100),
    pct_of_classified_comments  numeric CHECK (pct_of_classified_comments BETWEEN 0 AND 100),
    avg_score                   numeric CHECK (avg_score BETWEEN 1 AND 5),
    pct_1_star                  numeric CHECK (pct_1_star BETWEEN 0 AND 100),
    sample_reviews              text
);

INSERT INTO public.complaint_topics (
    problem_id, problem_name, category, bertopic_keywords, n_negative_comments,
    pct_of_negative_comments, pct_of_classified_comments, avg_score, pct_1_star, sample_reviews
) VALUES
    (0, 'Mixed issues in Lannister orders', 'Needs splitting', 'lannister, lannisters, lannister stores, stores, lannister com, lannister website, com, bought lannister', 398, 3.7, 5.4, 1.13, 87.4, '[nearest] id=a93139d9d1314158c080e3db7e79618b | 1 stars | I bought two products from this Lannister partner store and none were delivered, it''s been more than two months and I don''t give a return...

[nearest] id=4afaedad28ad2d549b9d2078736c6aeb | 1 stars | I always bought from Lannister and had no problems, but this time I didn''t receive the product.

[nearest] id=19de8a2ae12fc1763c7eea95c3289d95 | 1 stars | I am waiting for a response from the Lannister shops about the purchase I made and did not receive.

[nearest] id=05a12569f5604c3cc483efc0d186e1cb | 1 stars | The delivery time was 2 days ago and I still haven''t received the product. I have already sent an email to this partner store of the lannister.com but they do not respond.

[nearest] id=0cf1119c23bcdd9fa0e04c7ba3888aac | 1 stars | The delivery deadline has passed and so far I haven''t received the product; the Lannisters should be more careful when offering products from other stores. I have to chase after now buy paid and not receive

[random] id=770c2c8d31312c9bef213def9f75df34 | 1 stars | The company did not deliver the product, Lannister sent an email informing them that the company will not deliver the product and I cannot cancel the purchase.

[random] id=489f2b51dd763cad962012fe5d1998a7 | 1 stars | I''m waiting for the partner''s response, from the Lannister Lodge, and it''s a response because so far I''m just getting bored. I hope it all worked out in the end, thank you very much.

[random] id=fe86b6e6e75cec1a8e01c82493785ff6 | 1 stars | Besides the product being a coarse-finish reblique, made with the ratchet pin loose. 
And I''m trying to return it, but Lannister isn''t giving me that support.

[random] id=ae766d965b50c4a0e1bbae31b9b5aa2b | 1 stars | It''s been a month since I bought the book, I''ve already paid and so far haven''t seen the product. This can''t be done, Lannister!

[random] id=bed3d4e8bce049dc5831c518d6299e6c | 1 stars | I had to use the trade bonus to buy this product. Actually, I really wanted to have received the product I had originally bought, but as always, the Lannister pulled the black frid scam'),
    (1, 'Home delivery failed or postal pickup required', 'Delivery', 'post office, post, office, pick, pick post, home, shipping, paid shipping', 255, 2.4, 3.4, 1.24, 76.1, '[nearest] id=4f29f8cf81c5c0339f009e16f2ddc17d | 1 stars | My product was not delivered, they want me to pick it up at the post office on the other side of town, I paid to have it delivered to my house.

[nearest] id=c599c00c144f03e3837c5595f4b1cab7 | 1 stars | They simply delivered it to the post office for me to pick up and didn''t even inform me about it. Result? The product was returned to the store. I CANCELED!

[nearest] id=f28b2d3524f86a0501189aab29bbd7b5 | 1 stars | The product was not delivered, there was a need to pick it up at the post office

[nearest] id=f612acbcceaabea7adb2c3ef5e3193a1 | 1 stars | I paid a very high shipping cost to receive the product at my home and that didn''t happen, I had to pick up the product at the post office, I hated it

[nearest] id=12b47bc6b93e0e84e5548e2e2c5de0e2 | 1 stars | The post office did a terrible job, they didn''t deliver my product. I contacted them and they told me the product was returned to the sender, and they didn''t even make the delivery

[random] id=dd3e09a802675667fb9761109edea549 | 1 stars | I did not receive the product because the store did not include my last name in the delivery ID and the post office would not deliver it to any Cristiane

[random] id=59ed914a6b4b66d73f4bf8def88175fe | 1 stars | Good morning, I didn''t receive the product, I had to go to the post office to pick it up, I was upset because I paid the shipping cost, and this always happens, not only with your store but also with others, frustrated because I was deceived.

[random] id=dec47f96432fc0ade5e0c1d1c50fa157 | 1 stars | Companies that work with the postal service show great neglect towards their customers, as this "carrier" shows no respect to anyone.

[random] id=2733716358ddf04da0df237ba62445f5 | 1 stars | I looked at the post office warehouse

[random] id=55765c77e99a5b4bfe0d1a68527e0e49 | 2 stars | I bought it conveniently online but they didn''t deliver it to my house. I had to get it from the post office, I hated it, I don''t recommend it because I didn''t have the convenience of receiving it at home, even though I paid shipping. 😣'),
    (2, 'Mixed issues in store feedback', 'Needs splitting', 'store, recommend store, customer, recommend, commitment, disrespect, lack, terrible', 220, 2.1, 3, 1.16, 83.6, '[nearest] id=005eba8f7c09057f6ba364800d5af85e | 1 stars | Horrible store, hasn''t delivered my product to this day.

[nearest] id=cc34ff2b34f5ff3a75b828ee22ccd209 | 1 stars | I didn''t like the store, first purchase and they didn''t deliver my product.

[nearest] id=11ef0a68b4f16f04e4ca18c6977b719e | 1 stars | This store is very immature, it doesn''t deliver what it promises to its customers, delays, and still charges very high shipping to avoid delivery, I''m waiting for the product to arrive.

[nearest] id=e431f4b9a18c9f04a1694a1ed90f1886 | 1 stars | My product has not yet been delivered, I am very dissatisfied with the store.

[nearest] id=2f5ec02a316348944c8635c5b5f13e2a | 2 stars | I can''t rate the store negatively before receiving the product. But I wish it had already arrived

[random] id=ece9b4c91079d2cbba1e74f7d3a52963 | 1 stars | This company is a Marketplace of the Marketplace... it''s a mini-mall inside the mall and I really don''t trust it. Terrible experience, just inconvenience. It gets 1 star because they don''t let it give zero. I don''t recommend it.

[random] id=a05be7cf2d1ca6138d6df7beb4e9063b | 1 stars | Terrible product qualidade.no site is one thing when I received it, it was another.

[random] id=fa1f9dc69558010166573b91b569fc38 | 1 stars | I trusted the site for nothing, since it was a gift from a child and now, for now, I don''t recommend it due to lack of commitment

[random] id=c7719d43e09fd6435b51b0bcfea5a83b | 1 stars | I do not recommend buying from this site.

[random] id=f4e46354e0f577109f610bde000e2ed2 | 2 stars | I think it''s a wonderful store that has everything an agent needs.'),
    (3, 'Mixed issues with watch orders', 'Needs splitting', 'watch, watches, bought watch, casio, bracelet, replica, watch arrived, case', 198, 1.8, 2.7, 1.25, 74.7, '[nearest] id=38e7ab914245e2f84080e349f5e6810d | 1 stars | I bought a watch model and just received another product

[nearest] id=487cfccb76f0d38b26871324e800802a | 1 stars | I bought this watch months ago and to this day I haven''t received it, and I feel wronged and harmed because I bought it in advance to give as a gift and it hasn''t arrived until now!

[nearest] id=c79eed73ecc3e8905d22c2baaf49e047 | 1 stars | I received the watch and loved it, but it came defective. Broken😡 hand

[nearest] id=7293a136991305b11688f7508ad192d9 | 1 stars | I request the product to be exchanged because it came dented and does not fit the watch

[nearest] id=08857d1939b117eda18c0c898f06a83f | 1 stars | I bought the watch on November 25 and so far the product hasn''t arrived. I really wanted the product, but unfortunately I''ll have to cancel the purchase.

[random] id=6b0fd9d7bea27ff9740eca8c6b94b179 | 1 stars | I did not receive the Hello Kitty Women''s Wristwatch Adult Adult Pink Baby that was billed at NOVA along with the Hello Kitty Mp3 as well.

[random] id=a1c6a5e3d6798e790ece2df55fb0ed3f | 1 stars | I only received the product (Casio G-shock Ga-100cm-8adr Watch), the other one in the same order was not shipped.

[random] id=bbbcb16f9df6ffcb6f586559fe99db77 | 2 stars | I bought a Casio watch and it came scratched! Yes, scratched! I was very sad, because besides paying a lot, the product came damaged. And another thing, I paid 68.00 for shipping! That''s absurd. Never again!

[random] id=b17acdc70e373302a3827de08013f89f | 2 stars | Good morning. 
The submitted watch was similar, but the requested display had a different brightness.

[random] id=2e6b4bf87df432147106be62e5a425b9 | 1 stars | The product on display is not as we imagined, delivered on the correct date, properly packed, but if I had the chance to see the physical watch radio, I wouldn''t buy it. left unfinished'),
    (4, 'Mixed issues with bedding orders', 'Needs splitting', 'sheet, bed, quilt, pillow, set, king, cover, sheets', 194, 1.8, 2.6, 1.29, 71.1, '[nearest] id=4249487f998c20cd1fac5b0345b92579 | 1 stars | I bought two sheets, paid expensive shipping. And to my surprise, when I received it, instead of two sheets, only one came. Company with bad character. They didn''t even contact me.

[nearest] id=507b807c70276a11b8a95b74cc9de366 | 1 stars | I bought a bed cover and received a sheet as if it were a quilt, I was sad. I''m trying to refund the purchase or return the product or exchange it, no one gets back to me.

[nearest] id=5bdcd6ba34699124614ebc5512b4cd05 | 1 stars | I bought two sets of sheets, only one came.

[nearest] id=8edd42a7c561e11de943594bfae347e5 | 1 stars | I purchased 2 single bedspreads and only received 1 product. 
And so far I haven''t received the other quilt.

[nearest] id=e531cf1aebca7e96e2e55a08b44c0e2d | 2 stars | I received only 1 item..... The 2 sheets are missing and the purchase is on the Baratheon website as delivery made. I ask you to check what happened and inform me that I will receive the missing items.

[random] id=d84d15d9f16d5a88428efb4c67105239 | 1 stars | The cover is actually a very thin duvet. I bought it to protect it from my dog''s urine. It didn''t solve it, because the liquid was absorbed and reached the sofa.

[random] id=24bc02e6095efc7674ad030510e13881 | 2 stars | The bedding set does justice to the image presented on the product; it is beautiful, but it falls short in finish, with a lot of loose thread and the stitching was redone, leaving defects in the fabric.

[random] id=e45a61774c540130a135c7fddfcaafd2 | 1 stars | The technical specifications did not specify that it was 100% polyester.

[random] id=c84f22155c0a61c56c05b2576fa3b884 | 2 stars | I only received the protective cover, the white sheet didn''t arrive. Also, the protective cover did not meet my expectations.

[random] id=3eacad17243a8f2b31dbd153b04b7c35 | 1 stars | I bought a queen sheet but pillowcases don''t fit a 70 x 50 pillow. They are very small and narrow!! Baratheon, which has always offered quality products, left much to be desired!!'),
    (5, 'Fewer units received than ordered', 'Order fulfillment', 'units, unit, bought units, received unit, units received, units product, bought, ordered units', 192, 1.8, 2.6, 1.16, 84.4, '[nearest] id=67209c27777747cb146036caf17d8d19 | 1 stars | I bought 2 units, but received only one.

[nearest] id=d79d0189204c6823102e894bdefb8703 | 1 stars | I only received one unit and bought two units

[nearest] id=5db45b02ee878a99620dd009d313d9e2 | 1 stars | I bought 3 units and received only 1.

[nearest] id=f7f3805173f2f538002d03e1eb1ac44d | 1 stars | I bought two units of the product and they only delivered one

[nearest] id=f46c8482780ba9ea693a612ee6cead94 | 1 stars | I bought 2 units. After a delay in delivery, I received only 1 unit. The serious issue is that the product comes in individual packaging and with a receipt showing 2 units on the invoice. I received it yesterday with

[random] id=7fadec01fb32ec557238185841205463 | 2 stars | I bought two towers and only received one, and besides that, the invoice says 2 units

[random] id=e0a1b314c31570ee3ae8aad929e25168 | 1 stars | The supplier must have acted in bad faith, as I bought two units and only one arrived.

[random] id=c51c6bc140bde6714a903fc2f95b2e9e | 1 stars | If you buy just one unit of the spray, you pay for two units. The invoice lists two units. I need to be reimbursed for the amount corresponding to 1 unit of the spray.

[random] id=43149f150bda084967871c78a17c7d17 | 2 stars | I bought 02. I only received 01 units

[random] id=5a41eb0aac02b175aeabf14245a616dc | 1 stars | We bought three units and only two units were delivered. I await a solution to the problem!'),
    (6, 'Still awaiting delivery after a reported wait', 'Delivery', '2018, 12, 08, 04, 17, 03, 2017, supposed', 191, 1.8, 2.6, 1.15, 85.3, '[nearest] id=6387c2ef4ca190ef97609cec9622c66e | 1 stars | I bought the product on 02/20/2017; the delivery deadline was until 03/17: today is 03/21 and I still haven''t received it.

[nearest] id=0488ce54fae74a52af3255785ef718ae | 1 stars | I made the purchase on 02/22/2017 with delivery expected by 03/23/2017 and so far I have not received the product. If I still receive it, I will come back and say something else

[nearest] id=f5692aba3531e7c763c2d298e23c86f4 | 1 stars | The product was supposed to be delivered on 08/23 but by the 24th I still hadn''t received it

[nearest] id=ff02ba09f2b1da8905e79ad79d49b796 | 1 stars | I placed the order on 11/23 and to this day, 12/12/2017, the product has still not been delivered. Very delay!

[nearest] id=4c8731e5d46ca0469d369155bb11adab | 2 stars | I bought the product on 01/25/2018 and to this day, 02/26/2018, I still haven''t received it.

[random] id=161cba6d0c3a3ac0ec6bf86344b75719 | 1 stars | I made my purchase on 02/14 and so far I have not received my product. 
That is, more than a month 😡

[random] id=9593f64de45c9fbfdf5d1baeaea1309a | 1 stars | I need to know the delivery date because I haven''t received anything so far

[random] id=70d6896017414c74aca1a8f3669ac699 | 1 stars | The product was scheduled for 04/30 but has not been received so far and no call from the delivery manager. No email, nothing. I''m waiting! I still hope to receive it.

[random] id=33dc82b84f6ceddc425101a9ef995141 | 2 stars | To date, 01/26/2018, I have not received the purchased product. I request action.

[random] id=3c9aaa46b354327fa549c13a7e8a804a | 1 stars | Hi, I would like that if the product does not arrive by Monday the 19th, I will contact the bank so they can refund the 2 paid installments and suspend the others. I await your response'),
    (7, 'Order cancellation requests and disputes', 'Cancellations & returns', 'canceled, cancel, cancellation, purchase, cancel purchase, want cancel, requested cancellation, want', 175, 1.6, 2.4, 1.08, 92, '[nearest] id=2472b5b6cd68ea31c6e7f6a3d89bcd7f | 1 stars | I REQUESTED CANCELLATION AFTER RECEIVING AN EMAIL INFORMING ME THERE WAS A PROBLEM WITH THE DELIVERY AND I PURCHASED A SIMILAR PRODUCT AND IT ARRIVED DAYS LATER. AND NOW THEY DON''T CANCEL.

[nearest] id=08b0990850e58e9b24a57ba4e593f5db | 1 stars | I canceled the product and they still sent me the product

[nearest] id=54adef4b14a94b081b5b5e0606bee348 | 1 stars | I had canceled the purchase, but they still delivered it to me

[nearest] id=ca0161842bfb1a23616c4dd04eff951e | 1 stars | I requested cancellation and even so, they delivered the product to me.

[nearest] id=565425b36b89ddaed2e74d7ae72c40fb | 2 stars | I requested the cancellation of the purchase within 7 days (as regulated by the consumer protection code) and the cancellation was not made, the product was not delivered, and the payment was not refunded.

[random] id=3d3f50bb0120f5d9b78d21b0e918b1e0 | 1 stars | Since I bought it, I had been trying to cancel, but now that I have received it, I will keep the product, Stark and Targaryen, terrible service, they don''t have customer service!!

[random] id=ae288856fb6a1de8445f3e1ccf5f7bfd | 1 stars | I canceled this order, there''s no way to evaluate.

[random] id=7f39b9ce7cc270751773dc6c4d7ae297 | 1 stars | 30 minutes after the purchase, I canceled (I have a screenshot). Even so, you sent it, under the guidance to return it upon delivery, which was passed on to the doormen, who didn''t return it. I''ve already sent a message to you v6, which won''t solve it. Please remove it!!

[random] id=5496e008dfc5c325583f4e7299c98ca5 | 1 stars | One of the items in the purchase was canceled without me asking. It was said that I requested the cancellation, but that did not happen. I have not yet been informed about the reason for this cancellation.

[random] id=dbcefd7dc8deb9e869ddccf0a356ce76 | 2 stars | It''s not from the TAM. The tablet I bought and want to cancel the purchase, I already sent it back with 3 days after receipt and according to the law I can cancel up to 7 D. But they want me to pay the shipping, they don''t comply with the law'),
    (8, 'Mixed issues with cases and screen protectors', 'Needs splitting', 'film, case, screen, cover, glass, phone, film came, protector', 173, 1.6, 2.3, 1.33, 67.1, '[nearest] id=8d891fd83bbdc90ff372192433de162b | 1 stars | The case came completely damaged and scratched, with torn corners and all defective, the film didn''t fit properly on the screen, got smaller, both products horrible.

[nearest] id=6870672797f5d617b5b322f2d56c7e8c | 1 stars | Delivery delay, the product came scratched in some parts and the film itself for the phone is smaller than the screen.

[nearest] id=7e07e6095cacf11f3f5f1f21127d5aa1 | 1 stars | My purchase came halfway, I bought a phone case and a glass film, only the case came, the film didn''t come

[nearest] id=a417c83543d09b1cb270ab59221d47f3 | 1 stars | The item sent differs from what was requested (cell phone cover) and has damage to the film and the cover

[nearest] id=edf9402bf12c978595a0b4bc5f994765 | 1 stars | They sent the wrong case and, on top of that, the film was cracked, I don''t recommend anyone buy it.

[random] id=a72a99a64cbebe9251c9848586521329 | 2 stars | The cover came okay, but the glass film came out wrong.... Smaller....

[random] id=2d1ea46ede4050ef41e09438fba6dbe5 | 1 stars | The product came correct, but defective. The smaller lenses are cracked.

[random] id=83402b35025cdc5fbba85a0891d2effb | 1 stars | Not suitable for 15.6/inch notes.

[random] id=2cc14832b5ef2ba3d5cd2376a09a882c | 1 stars | The film was completely destroyed.

[random] id=1159af6c66160e07c76f16d9f09098ed | 2 stars | The product came with a lens from another brand that causes visual changes; I have previously bought glasses from the same brand and didn''t have this problem. It seems only the frame is original.'),
    (9, 'Item or packaging damaged on arrival', 'Product condition', 'broken, box, packaging, dented, damaged, product came, came, broken product', 165, 1.5, 2.2, 1.35, 65.5, '[nearest] id=556e5259e2d5b0cbeec371d7a22bef5a | 1 stars | The product came damaged

[nearest] id=cb770d3c460119845882aa6a04606e56 | 2 stars | product came damaged

[nearest] id=43bf7d48ee35e1ef767b97badbbe7cd7 | 1 stars | The product arrived broken

[nearest] id=9b7f186bdb84e90acc8ac7af8a67016c | 2 stars | Product arrived on time but came broken

[nearest] id=aa06519a57b802f420fd54410ad60613 | 1 stars | Product arrived damaged, with a crack in the source body, but functional. 
But the fact that the product arrived this way shows that the seller did not take proper care during shipping.

[random] id=9f2b2dee044af4983b7728ff87f43564 | 1 stars | So far, I haven''t received my painting!

[random] id=5eaea38d05e6ac902677e4168b152473 | 1 stars | Very bad!! They packaged it folded and so when you fill it it''s hard to unwrinkle!! Terrible... I''m dissatisfied with the product... Disappointed.

[random] id=e27220c796a4658d488692fe690a6596 | 1 stars | Product does not come in packaging

[random] id=b60a9a10bcd1e57d892b948ee76a2dbc | 2 stars | The box came semi-open 
Tear 
In poor transport condition

[random] id=5b87266f620e320027bdd2fde00d934f | 1 stars | Product came with only 2 fixing screws. 
A simple conference was missing. 
In this case, it takes longer to receive the missing parts or to return the product.'),
    (10, 'Fewer units received than ordered', 'Order fulfillment', 'products, bought products, products received, bottles, products delivered, bought, products arrived, paid', 159, 1.5, 2.1, 1.28, 72.3, '[nearest] id=ecbe2c616d3374375dcb7452cda5c382 | 2 stars | I bought three products and received only one.

[nearest] id=c84bef868136eeafcd72f6e1bf5e1a44 | 1 stars | I only received one product, ordered two

[nearest] id=07a1d72676ab129e2be3b5714ab08a3b | 1 stars | I bought two products, but received only one.

[nearest] id=f8b4a1effd5b4f98a79b0632807769ba | 1 stars | I bought 2 products, delivered only 1

[nearest] id=20837da7ec7a629d9c0ab70280c5cf3c | 1 stars | I bought two products and received only one.

[random] id=77bb1cf61b23d884784c7b481fb06183 | 1 stars | ONLY 1 PRODUCT OF MINE ARRIVED, I WOULD LIKE TO KNOW ABOUT THE OTHER

[random] id=670a863b733d2402cd1a8262fed4d1aa | 2 stars | I was surprised when only one product of what I had ordered arrived. Then I realized they would be delivered by two carriers. So far, I haven''t received the other merchandise. Worried.

[random] id=77993d6e04c0cae199a6b183ec708625 | 1 stars | I bought three products, but only one was delivered

[random] id=4aa626e0bb885f7c6f0b591897f31a40 | 2 stars | I BOUGHT TWO PRODUCTS AND ONLY RECEIVED ONE PRODUCT AND TWO PRODUCTS WERE CHARGED.

[random] id=3e1efa04ea755b0cbe9110ddc79f0747 | 1 stars | I BOUGHT 4 BOTTLES OF VITAMIN D3, I PAID EXPENSIVE SHIPPING AND ONLY RECEIVED 3 BOTTLES. I WANT TO RECEIVE THE ROOM THAT COST R$ 260.00'),
    (11, 'Wrong color received', 'Order fulfillment', 'color, pink, black, wrong color, blue, red, white, wrong', 157, 1.5, 2.1, 1.3, 70.1, '[nearest] id=91c74885288d4c0dd35fcf95841bce3c | 1 stars | I received the product, but it came in the wrong color.

[nearest] id=374ff0f46ff482b92a8794eda1c7c47f | 1 stars | One of the products was delivered in a different color than requested. The seller should inform the customer of the exchange before shipping the product.

[nearest] id=159788f33783b4c6bb916925cd35eba3 | 1 stars | The product was not delivered in the requested color!

[nearest] id=836ce0716522eb7ef452806e28597884 | 1 stars | Product came with the wrong color.

[nearest] id=dc2faf0586833fc2ba199a2af71dfa60 | 1 stars | it came in the wrong color, I ordered one color and another came

[random] id=93e2dd9df2468a423c01dd5017caa88f | 1 stars | On the website, the product looks one way and when they sent it to me it was sent in the wrong color, even though there were no color options, and in the ad the product was white

[random] id=4920789b5eed4298d3899a22de90171b | 1 stars | I ordered the product in black on the website and it came in silver, I will request an exchange and hope I don''t have any headaches.

[random] id=b16c90ec46b84dadbffc23997cff67ae | 2 stars | One is khaki, and the one is roses blue. Good

[random] id=11912dbae5f169782098a20fc51c0b33 | 1 stars | I bought the product and when it arrived it came in pink, instead of the red color as in the photo... I requested product cancellation more than a month ago and so far no refund... very slow

[random] id=0de6a1e4db45949471e4bb262d2fd317 | 1 stars | I ordered the L2 color and received the L3 color. If it wasn''t in stock, just let the customer know if they wanted to wait or cancel the order. Now I ask to make the return and I have no response.'),
    (12, 'Mixed issues in Targaryen orders', 'Needs splitting', 'targaryen, lannister, targaryen company, lannister targaryen, partner, company, targaryen partner, stark', 149, 1.4, 2, 1.11, 89.3, '[nearest] id=6ff033d3000cf4df9f48c7ba3a9b65e8 | 1 stars | I had to cancel the purchase, the seller couldn''t deliver the product on time. I believe Targaryen is the seller''s intermediary, what a shame.

[nearest] id=c6db613e18ea44aa7d2cc3257335c378 | 1 stars | I bought the product trusting the Lannister shops and not the Targaryen, which apparently did not deliver the product on time to the Post Office, and I did not receive clarification from the Targaryen, but the product arrived, thanks

[nearest] id=a755a44b7ea3ce56fa2e12b9c8cb7193 | 1 stars | I am very dissatisfied with this Targaryen store, I have already paid for the product and it was not delivered on time, I want my product delivered urgently!! I hope Targaryen and Stark resolve this.

[nearest] id=64977985e85c95cd042c74001a04310d | 1 stars | For now, I do not recommend the Targaryen company because the goods were not delivered!!! Deadline 06/02/17 there was always someone at home waiting for delivery.

[nearest] id=59867971992faa2c0b070154c9a8265d | 1 stars | I have already bought with the Lannisters and the product was delivered on time, this Targaryen partner is delayed.

[random] id=a16c9919704ea98d84978508f876bee2 | 1 stars | The note came with the name of another company ''spend little'' which had already canceled an order because they didn''t have the product they advertised, Targaryen sent another product without even consulting my opinion

[random] id=85e98e2ef8f8d68d6c17c0372107d351 | 1 stars | Targaryen I don''t recommend

[random] id=c74815287f44d60ea65c7c4399ae4136 | 1 stars | Merchandise was not delivered, I want you to review it with Targaryen

[random] id=7f6fa9d9dbd9d037c2c31af32792f622 | 1 stars | Targaryen company, sells the product and understands nothing about it. Sends for a speech therapist.

[random] id=c48c71a629b1cc4ca4683a95374dd371 | 1 stars | Good promotion, purchase made. 
But when it came time to receive the goods, only part came! Now what do I do? 
Who will solve this problem? Look, I trusted the Targaryen.'),
    (13, 'Fewer units received than ordered', 'Order fulfillment', 'items, item, boxes, bought items, received item, items received, bought, invoice', 144, 1.3, 1.9, 1.18, 81.9, '[nearest] id=769b1b2382301d920be23e641e13a049 | 1 stars | I bought two items and received only one.

[nearest] id=fb6f26ebc82f235251ee0f794cf07179 | 2 stars | I bought two items and received only one.

[nearest] id=80f1340fba5fdae06be5b19a498541b0 | 2 stars | I bought two items and received only one.

[nearest] id=314b8b954af134b57a2cbced5f90e956 | 2 stars | I ordered 2 items, only 1 arrived.

[nearest] id=59a2981fe58ff6620e59ead6ba37f5a3 | 2 stars | I received only 1 item from the order

[random] id=695811bb6a2b4e00a7b090226755699c | 1 stars | I bought 4 slicers and received only 2. And now ??? How should I proceed???

[random] id=3f016a70ae6a9a2f9df541466d55ca1e | 1 stars | I BOUGHT 2, ONLY 1 WAS DELIVERED. I''M WAITING.

[random] id=d4af5e95b270e8db1b31d2bbb53f5312 | 1 stars | 1 item still to be delivered.

[random] id=36807cdb2c3d4cffd2828d26b97497da | 1 stars | I bought 2 and it came to one

[random] id=d346a8706243f6153b1b03919561ae1b | 1 stars | Hi, good evening - I still have 1 item left from the purchase.'),
    (14, 'Poor product quality', 'Product quality', 'quality, quality product, low, low quality, product quality, poor, poor quality, expectations', 137, 1.3, 1.8, 1.42, 58.4, '[nearest] id=320d5a96fe899d7d13d63f75697de2bf | 2 stars | The product was not what I expected and low quality

[nearest] id=e9decc182db01f37f414941a5b2ccf5a | 2 stars | Very low-quality product

[nearest] id=a7ad43b7ff55f5fc5a10be2d3edc498e | 2 stars | The product is of very low quality

[nearest] id=e8ed320ac9b85bbbd59652cf22a942ad | 2 stars | I didn''t like the poor quality product

[nearest] id=e751faaae76c4ef082be4c4317226b49 | 2 stars | The product doesn''t have much quality. It wasn''t what was expected.

[random] id=83be1b4f12e4dd0b57d51767ca9d4039 | 1 stars | Poor quality merchandise

[random] id=0d53eac38f4797fcdadf26d7810dacb3 | 2 stars | Very expensive, and even buying more items, it keeps getting more expensive...

[random] id=a277415050a28b26c4e345774221d730 | 1 stars | Bad product for the price charged.

[random] id=5f3500798d575c8915789a3592d7acf1 | 1 stars | The product is not good at all, I was very dissatisfied.

[random] id=54043fa6b286f1ea8eb953287130fbf7 | 1 stars | Low-quality product, ridiculously small size. 
I regretted the purchase'),
    (15, 'Mixed issues with printer cartridges', 'Needs splitting', 'cartridge, printer, hp, ink, original, black, colored, compatible', 136, 1.3, 1.8, 1.17, 83.1, '[nearest] id=800ecf1cd969726c138591fcf06a6275 | 1 stars | I bought two printer cartridges in the same order, paid for both, and only one cartridge arrived. I can''t talk to anyone about this.

[nearest] id=4fd75e3e1d8f3e33dc48d284e9209332 | 1 stars | THE CARTRIDGE THEY SENT ME IS NOT ORIGINAL, AND THE PRINTER IS NOT ACCEPTING THE PRODUCT. 
I WANT MY MONEY BACK.

[nearest] id=5827916d0e87e4662e3aee776f041919 | 1 stars | I received my order, three "original" HP printer cartridges, but when I installed them in the printer, it refused, saying they were refilled. I requested a return, sent it on 07/16 and nothing.

[nearest] id=d0233fbba83f61318f600b4f27d4e57d | 1 stars | They delivered the wrong cartridge. I ordered 2 black HP 60 XL cartridges and they delivered 1 black 662 XL cartridge and 1 color 662XL cartridge. I am waiting for the exchange

[nearest] id=25aa5c6f0dc303863905a0ade6791d6b | 1 stars | I bought 2 cartridges and they delivered 1 to me, so far they haven''t contacted me after complaining to resolve my situation and worst of all, I need the goods and my printer only works with both

[random] id=d8b5d650c5ef91e995df38d4b0682112 | 1 stars | The cartridge does not work on my HP printer, the cartridge chip is not the same size as the cartridges used for this printer, it is not compatible with HP 4280, it is not an H 60 XL cartridge

[random] id=c8d86e9469cc55281daf9bb4a3f17507 | 1 stars | Sale of counterfeit/used cartridges (message from my HP printer when I tried to install the cartridges). Measures only under pressure. Huge waste of time with the whole process.

[random] id=e80800555dd5f262792694d3e3e5e9b1 | 1 stars | I received 2 pirated cartridges. One even without an invoice. Out of the box, without the HP brand name. I want to return this product, which is even illegal, but especially: IT''S NOT WHAT I BOUGHT.

[random] id=e38e73492870c7c62a45ff3ea58c9dde | 1 stars | It doesn''t deliver what it promises; after installation, it leaks through the cartridge, even after following the instructions, it''s not worth it, money wasted.

[random] id=cb6b5f55da128bdec95389796e7d6cc5 | 1 stars | The product photo in the listing is an original HP 933XL cartridge. The cartridge they sent is a counterfeit. I have photos of the two of them'),
    (16, 'Mixed issues with furniture orders', 'Needs splitting', 'chair, table, backrest, seat, missing, base, bought, came', 129, 1.2, 1.7, 1.18, 82.2, '[nearest] id=0f4f901f29f85eb7eb6e03bdbddaa101 | 1 stars | The chair I bought didn''t arrive, they sent me another one, and besides waiting almost a month for the delivery time, we still received it wrong.

[nearest] id=705a464d341a61e276d774641a7da5e4 | 1 stars | I received one of the two chairs I bought. I am waiting for a response and so far nothing!

[nearest] id=b0f8f76db3f180bb8f12f90ca671f35b | 1 stars | I bought 2 chairs and received only 1. They dismantled a chair all scratched and dusty to send me completely different from the advertising images

[nearest] id=ad72e19af43707ca31b19a13ff43cff0 | 1 stars | I ordered two chairs, and only one came, and on top of that, there was a missing part, so I want to return it.

[nearest] id=602931e4512187191360f885c42de614 | 1 stars | I bought two chairs but only one was delivered

[random] id=df5d8e80fcf14fca31adc202784ccb03 | 2 stars | I bought the chair but received another product that does not match my order. 
I demand cancellation and a refund of my money.

[random] id=ae9e341f1395ddf511fd3d830c272d4d | 1 stars | The product does not have good quality and the screws for fixing the backrest are missing. I will still have to look for the specific screw on the market to be able to use the chair. I do not recommend it.

[random] id=0cac8fef1bcba2a3335b132807520f6d | 1 stars | The product came with the wrong mounting holes. Unfortunately, the chair won''t last 3 months of use. I don''t buy more assembly products online anymore.

[random] id=a3fd9317a7bd364f2c2f247d213262ae | 1 stars | I bought the chair with an estimated delivery time of 2 weeks, it''s been more than 30 days and nothing from the chair. I bought the same chair on another site for a friend, she received it in 20 days and I got mine nothing

[random] id=4ea4c495d7b4ebc3ddd5dbee6e7813c8 | 1 stars | I bought six (6) chairs and received 4 (four)'),
    (17, 'Delivery deadline missed', 'Delivery', 'deadline, expired, deadline expired, deadline passed, passed, product deadline, delivery deadline, delivered deadline', 128, 1.2, 1.7, 1.15, 85.2, '[nearest] id=18debce9cbe8217978c9c7ba8f5d826e | 1 stars | The delivery deadline has passed and I still haven''t received the product

[nearest] id=986820c39b1a0f1c99bf0592080078bd | 1 stars | The delivery deadline was not met, I still haven''t received the product

[nearest] id=1bfec3e913196c72c1ea06fc8816bd9c | 1 stars | The deadline has passed and I haven''t received my product

[nearest] id=66b994e29ad2545df76fd8fb2bedbe6b | 1 stars | The delivery deadline has passed and I still haven''t received the product.

[nearest] id=175c6ac7adca93a84e55e9e0658386e7 | 1 stars | The delivery deadline has passed and I still haven''t received my product

[random] id=71fd2bd9edec8a1cd368a5fa173979d6 | 1 stars | Did not meet the deadline.. Did not have the capacity to deliver my product...

[random] id=034f7f4aa2f818cb3c74f5f00d9a44db | 1 stars | The delivery deadline expired on 12/28/17 and so far I have not received my product.

[random] id=285b75d9148dc5a604d1c42541224f09 | 2 stars | The product has not yet been delivered and the deadline has already expired since 03/06! I would like an update from you on this situation! Thank you!

[random] id=fcfc31341f9eb4b38ab788484d8e0401 | 1 stars | I DID NOT RECEIVE THE ORDER WITHIN THE DEADLINE AND I STILL HAVEN''T RECEIVED THE PRODUCT ONE DAY AFTER THE DEADLINE.

[random] id=a494245932f5649aa52cc096a3fd36c7 | 1 stars | A PRODUCT FROM ANOTHER BRAND WAS DELIVERED, THE DEADLINE WAS MISSED, SHIPPING WAS EXPENSIVE, IN SHORT, THIS PURCHASE WAS A DISASTER'),
    (18, 'Order not received at time of review', 'Delivery', 'waiting product, waiting, product waiting, waiting waiting, delivery waiting, awaiting, waiting order, waiting delivery', 126, 1.2, 1.7, 1.17, 82.5, '[nearest] id=c7fb23cd8188e9ed9136d6b84ec117c6 | 1 stars | I am waiting for the product to arrive

[nearest] id=dec3b89256e4f35e00cf26fb0e016ba0 | 1 stars | I AM STILL WAITING FOR THE PRODUCT TO BE DELIVERED

[nearest] id=8e954c79dc2fc426d5f17035e9bb22dd | 1 stars | I am waiting for the product to be delivered.

[nearest] id=8e954c79dc2fc426d5f17035e9bb22dd | 1 stars | I am waiting for the product to be delivered.

[nearest] id=d5ee3f1981fe3552a2e21a0958b9d338 | 1 stars | I''m still waiting for the product to arrive.

[random] id=355339576f48f592b470124ab84eb016 | 1 stars | still waiting

[random] id=e6efc6e5b9e1e334a1eb4b2ed30b7d50 | 1 stars | I am waiting for delivery.

[random] id=33f1e19bd238b6d93aa1b4468aa681b9 | 1 stars | I''m still waiting for the product!!

[random] id=65002ef06d60405421812c7ee7d2e39a | 1 stars | We are still waiting for the product to arrive

[random] id=13d59f92b1b783972b14b3dad17c4ee1 | 2 stars | I''m still waiting for my order to arrive'),
    (19, 'Order not received at time of review', 'Delivery', 'order, order delivered, received order, order order, delivered order, delivered, receive order, order did', 118, 1.1, 1.6, 1.13, 87.3, '[nearest] id=372a9075832d98efe0bdeab7af001209 | 2 stars | My order was not delivered

[nearest] id=a76939c8aadc8535391f7f2117594b86 | 1 stars | The order was not delivered

[nearest] id=aed4d3206b5f7198dcfa96d99877d6ff | 1 stars | the order was not delivered

[nearest] id=a83253201bb3ee4c020d9b42f1cfac38 | 1 stars | Did not deliver the order.

[nearest] id=c9da9041b82c7a8dc342f5244e2f9d21 | 1 stars | I did not receive the order

[random] id=eb29c16f2a5cf444dd0c6f608c9f7ce7 | 1 stars | Guys, I still haven''t received my order. How do I get you to send it again

[random] id=7f2bc80552ac81bc0f6972735d9c71f7 | 1 stars | sold and did not deliver

[random] id=d8d3640343ff17b02e1d071ce13365c3 | 1 stars | You should make some direct contact with the supplier, my order hasn''t arrived yet, so now?

[random] id=779adfa09e476714bcc18fbf0ecb7ef3 | 1 stars | I did not receive the complete order and it is listed as delivered

[random] id=7c2013da5deb234dd801f4f59f3db5ae | 2 stars | I haven''t received the delivery yet'),
    (20, 'Delivery delay', 'Delivery', 'delay, delay product, reason delay, delayed, delivery delay, reason, product delivery, delay delivery', 111, 1, 1.5, 1.16, 83.8, '[nearest] id=d5ec0edbe1505d4f8c80f52d9c19f98d | 2 stars | Delivery delay, I still haven''t received the product

[nearest] id=9e44facffa4133c681f86fae56a50a6a | 1 stars | I found the delay absurd, since the product has already been paid for and still takes 1 month for delivery. And so far I haven''t received it.

[nearest] id=98eaf3a20ac997b34bf433ac0979f4e2 | 1 stars | Delivery delay, so far I have not received my product.

[nearest] id=e7c054f53e3bf6882ed9fe134ed85e1e | 1 stars | The product was not delivered, nor was I given any explanation after complaining about the delay.

[nearest] id=baaba628eaceecb3392b703a1bab6c4e | 1 stars | I did not receive any response from the website regarding the delay in product delivery

[random] id=a5510f97c58b6b720d1dd57f070cad96 | 1 stars | I have not received my product nor have I received an explanation for the delay so far.

[random] id=63f20b8f065dd05018d60a9b30e9c9aa | 1 stars | It is regrettable. No statement about the reason for such a delay

[random] id=5cebd0cb812691be648e2be73527bfce | 1 stars | Terrible, besides the delay they also sent the wrong product.

[random] id=94ca559874f068172814b5e4b2a9c7d1 | 1 stars | Product has not been delivered so far. Two-day delay with no delivery date

[random] id=f15fdbd3563d47306d26495ec72b24d1 | 1 stars | The product was not received on time without any justification explaining the reason for the delay'),
    (21, 'Product differs from listing', 'Product listing', 'different, ad, product different, match, advertised, does match, different advertised, received different', 109, 1, 1.5, 1.26, 74.3, '[nearest] id=b350f1b9ce136bb7ccb02ac6398106fb | 1 stars | I received a product different from what was advertised

[nearest] id=4e7db7d9bdafdd99952285cc366d108a | 1 stars | The product I received is different from the advertised product.

[nearest] id=6137736e63c63b146f3012dd3419e657 | 1 stars | I received the product different from what was advertised and purchased.

[nearest] id=124417371f543ee236aef75b02bdee6d | 1 stars | I received a product completely different from the purchase I made

[nearest] id=a8cb2e8b615b19d7212f5335d343977b | 1 stars | I received a different product from the one I ordered

[random] id=51a1578250f045f0a1044b653ee9b3be | 1 stars | product different from advertised

[random] id=f67200897bebcf89fd62b89e12fc0ba8 | 1 stars | I received a product from the same brand, but inferior to what I had bought, without any warning from the supplier.

[random] id=976bb499880eb3830b527dfa58758c94 | 1 stars | I bought a product that was advertising something and the product doesn''t match the ad

[random] id=45f28c562543ef47c821e037ec83ef39 | 1 stars | I bought a product and the company sent a similar and cheaper one. I contacted them and they didn''t respond at all about the discrepancy.

[random] id=9d8bb938630baaf7c30146d64ef4acbd | 1 stars | Product in advertising is one of what arrived and another'),
    (22, 'Mixed issues with curtain and shower orders', 'Needs splitting', 'curtain, shower, fabric, 00x2, curtain didn, 80, microfiber, room', 105, 1, 1.4, 1.24, 76.2, '[nearest] id=e7b22b33f3399ab9106214f86e5edf6d | 2 stars | I haven''t received my curtain yet

[nearest] id=1bf84cc8a4d06643a6a9685b7d62bb80 | 2 stars | I bought 2 curtains and only one curtain was delivered

[nearest] id=0bab9abf1967a9198c0e8999c17a21f4 | 1 stars | I bought a curtain and still haven''t received the delivery

[nearest] id=be3e7863de7cc56b7079bc9573b88069 | 1 stars | I bought two curtains, but received only one.

[nearest] id=f0b3200e9e35b724fcee709f7a98a1c4 | 1 stars | I bought two curtains and received only one. 
It was meant as a gift, but unfortunately it didn''t work out.

[random] id=5ef92067b11aa8f999ace9e9edcda377 | 2 stars | I only received the bag, the curtain I didn''t receive.

[random] id=17294ce926f77bb6992d94e9801742d0 | 1 stars | The shower arrived without the diverter shown in the photo. I have already complained to the KDT Customer Service (SAC) issuing the invoice on 03/07/2018 and so far nothing has been resolved. Please take action.

[random] id=6c13a8aa5925745be1de7afc96648c14 | 1 stars | I only received the curtain.. I didn''t receive the roll.. and it says as if I had delivered the 2.

[random] id=6e7e6278911969870916b6ebde2df109 | 1 stars | When I purchased a blackout fabric curtain as shown in the ad photo, and I received a plastic curtain, nothing like the ad photo, I always bought it at Baratheon and this never happened

[random] id=8a8685c5c82139492c1c2ffc9c34b784 | 1 stars | I want to exchange the product. Mega thin curtain fabric'),
    (23, 'Product does not work', 'Product quality', 'work, does work, doesn work, does, device, product does, doesn, turn', 94, 0.9, 1.3, 1.24, 75.5, '[nearest] id=d0f2985aa442230cb24eecd798bd7b9a | 1 stars | Product does not work.

[nearest] id=002d6d967b7d3bba097310297327864d | 2 stars | Product does not work

[nearest] id=a61e65fa1f26b3bf0240a351bd2c94b0 | 1 stars | Product does not work

[nearest] id=6d27bb9cc292221e17c055cb27db588c | 1 stars | product does not work

[nearest] id=933dfa39094550ecc5f4f95bb63f2260 | 1 stars | PRODUCT DOES NOT WORK

[random] id=709086a071bbf6258e18eac1486f09bb | 1 stars | On the first day I used the product, it no longer worked.

[random] id=4eac7f82d8b96f97726ff9d5d9c0d00f | 1 stars | Despite presenting the correct description, the product does not work, wasted time and money

[random] id=8ca71915bddcfa5879516b3c660c999b | 1 stars | In the package sent to me, I found only one of the 2 devices ordered and still defective because it didn''t work, probably due to defects.

[random] id=99e44e41e2a7ba7ffe9bf13f64e2bbac | 1 stars | I bought it and it didn''t work

[random] id=49478943bfa2f9242c0d54d1fc33ddc2 | 1 stars | Arrived defective, won''t turn on'),
    (24, 'Missing invoice or invoice without goods', 'Needs splitting', 'invoice, invoice product, issued, invoice issued, send invoice, send, received invoice, arrived invoice', 93, 0.9, 1.3, 1.19, 80.6, '[nearest] id=a939b6e30c8f8cf189c471d3f3f98f0e | 1 stars | I received the invoice without my product, the delivery status says it has already been delivered. But they only gave me the invoice.

[nearest] id=b882862262e8588441192394b205ee46 | 1 stars | I only received the invoice by mail!!!!

[nearest] id=0c16080193a563918ba9957c1b676830 | 1 stars | product did not arrive nor was the invoice issued

[nearest] id=b28309e8253951a954123e039d3242f7 | 1 stars | Product was not delivered. No invoice was sent. Complaint phone number does not work.

[nearest] id=82a51d551e434e948dff8d4b15bd8da1 | 1 stars | DESPITE MEETING THE DELIVERY DEADLINE, I DID NOT RECEIVE THE PRODUCT AS PER THE INVOICE

[random] id=9d164a17834985704a1fa09f25f26bb5 | 1 stars | Has not yet issued an invoice for the product, product paid on 10/25/2017 - Today: 11/13/2017.

[random] id=b72b9ca42368b47db990e1d964b07c5e | 1 stars | Purchase made on 11/28 and the invoice has not yet been issued....

[random] id=1ac272696a65fa7f9ea2a38ab73fd55a | 1 stars | Not even the invoice was issued

[random] id=da20a9b72ca01eb955137baba5abe1ea | 1 stars | A long delay to send a product, it took a long time to get a simple invoice and send the product, which even didn''t arrive!

[random] id=2f366b6a18fb7c504494693c19595d13 | 1 stars | I have not yet received the product; since there is no invoice, the product was not released'),
    (25, 'Order not received at time of review', 'Delivery', 'product did, receive product, did receive, receive, did, product, product receive, product send', 89, 0.8, 1.2, 1.07, 93.3, '[nearest] id=9e9cd47057bc1f3a2aaf5343c3895358 | 1 stars | I did not receive the product

[nearest] id=3f2e235eb284ac958e47a1de21cf5705 | 1 stars | I did not receive the product

[nearest] id=15bac14f79d25c34c3e40f126f3c2746 | 1 stars | I did not receive the product

[nearest] id=76f18b7270462e9e53f1f1f1872396ae | 1 stars | I did not receive the product

[nearest] id=b29b505c1b5099a0ecc76b2cfa96e140 | 1 stars | I did not receive the product

[random] id=f3dd532fdc3a42a4c9b1446f0601469c | 2 stars | I did not receive the product

[random] id=963fdf18483307c062e3a3623c99ad12 | 1 stars | I DID NOT RECEIVE THE PRODUCT

[random] id=2e68adb91fc0eb9ff9ef97c79dad5104 | 2 stars | I DID NOT RECEIVE THE PRODUCT

[random] id=0e14328c3b11b13f12f258be554fa682 | 1 stars | I did not receive the product

[random] id=806347730f5897d67192f63b420365b8 | 1 stars | I did not receive the product'),
    (26, 'Mixed issues in Stark orders', 'Needs splitting', 'stark, stark website, buy stark, bought stark, 17, website, stark partner, contacted stark', 87, 0.8, 1.2, 1.07, 93.1, '[nearest] id=71ae9710ebbc7cace6f537908cc91fce | 1 stars | I did not receive the product, the Stark website does not update and it has already exceeded the delivery deadline

[nearest] id=b72bd3fd585afc34753bab0faa77d064 | 1 stars | I received the product on 12/15/17 and sent an email to Stark about having received the product with a defect. Stark informed me that it would be forwarding it to the partner. Awaiting resolution.

[nearest] id=e8e6ec36ab309ed7d9b718d0cd9fda90 | 1 stars | ORDER APPROVED ON 10/06, DUE TO DELAY ORDER CANCELLATION ON 10/17 AND EVEN SO, THEY SEND THE GOODS. I HAVE BEEN TRYING, SINCE 10/20, TO CONTACT STARK BUT I HAVE NOT RECEIVED A RESPONSE/RESPONSE.

[nearest] id=2fcff1e65580feb6ad3d7f26461b3693 | 1 stars | They make the product available on the Stark website, but it was unavailable in the store. I completed the purchase, which, by the way, was approved, and then I was informed that it would not be possible to send me the product

[nearest] id=05c1a1a0050664a53d7d67b59e896a4d | 1 stars | Stark is no longer the same store as it used to be. So far, the information is DELIVERY DIFFICULTY. I would like to know what happened.

[random] id=fcdea210ee5ffd202cd6c22330e6a428 | 1 stars | I did not receive the product nor satisfaction. 
For God''s sake, I need a phone number to talk to a HUMAN on stark, the IVR doesn''t solve anything.

[random] id=aec3dbc2abda0063d1a7ec645fab57c8 | 1 stars | I made the purchase on 08/02 and waited for the 16 business days for the expected delivery, but after 17 business days, in the Stark app, the product is unavailable and I have to cancel the purchase

[random] id=4abf3699c28d04dfda4fc9714c3126f5 | 1 stars | Hello, my product arrived on 08/31, but it arrived wrong. I ordered a Western Digital Passport X 2TB External Drive and a lower Seagate one came. I would like to know how to exchange or return it. Thank you.

[random] id=99241e07e2f135e5aadbf34f46398b27 | 1 stars | This is a gift for the child. I asked Stark by email and received no response. I asked for INFORMATION ON DELIVERY but curiously the order was canceled without my request. Where is my money?

[random] id=7c6c7ccf05ef060e45271ea504ae4046 | 1 stars | I would like to know when I will receive my order. I cannot speak with Stark. I expect a response as soon as possible. 
Best regards'),
    (27, 'Order not received at time of review', 'Delivery', 'receive product, did receive, receive, did, response, haven, didn receive, haven received', 85, 0.8, 1.1, 1.06, 94.1, '[nearest] id=78869498cf4fa18c659a978c8d2399cb | 1 stars | I did not receive the product and the company says I received it.

[nearest] id=5cbadc767f729b9eea2590ccd5c92878 | 1 stars | I didn''t receive the product, I tried several times to talk to you and couldn''t, no one helped me explain why I didn''t deliver what I bought! I''m dissatisfied!!

[nearest] id=987c88f7a9f2f70556b955766b2dbcf5 | 1 stars | I did not receive the product and had no contact from the seller!

[nearest] id=317fe58503a6f37404cce852649ca0b4 | 1 stars | I did not receive the product, I was very disappointed

[nearest] id=da3dd52bc21a6eba22325b1697d3cca6 | 1 stars | I did not receive the product. Terrible company, I do not recommend it.

[random] id=1dc746e02441451c76b88a5338019e0c | 1 stars | I did not receive the product and the retailer does not bother to provide the customer with the slightest satisfaction.

[random] id=7130bba8cbc04947b1f0f481e549367f | 1 stars | I still haven''t received the product, because I bought 3 and only 1 was delivered and no one contacted me to give an explanation, not even the Américanas store, I want my products.

[random] id=85f5e7fd31952fe2733c02f90ff88d38 | 1 stars | I didn''t receive the product I bought, I want to see now how it will be for exchange!!

[random] id=1ae4100b35bcffc90fa53912c98c935f | 1 stars | I am extremely upset, the product did not arrive, I cannot contact the store.

[random] id=1396f8310755a60b6485d1c828a1604a | 1 stars | Terrible deal. I bought it and to this day they haven''t given me any explanation. They just didn''t deliver the product. Nonsense'),
    (28, 'Refund requested or still outstanding', 'Refunds & billing', 'money, refund, want money, want, refund paid, receive product, product refund, money did', 84, 0.8, 1.1, 1.06, 94, '[nearest] id=c66e6da7d72eee6a37f0f1f8abe7a105 | 1 stars | I want my money back. I still haven''t received the product.

[nearest] id=607a71eb8a3409f2278e3f66ce4b8edd | 1 stars | I didn''t receive my product, I want my money back

[nearest] id=f37f5e8a661a4f8ef464b7b0207675a3 | 1 stars | I did not receive the product and I am having trouble getting my money back

[nearest] id=6d8ef08001ae775011c4efd99fc1b907 | 1 stars | For over a month after purchase, I still haven''t received the product. I request a refund of the amount paid.

[nearest] id=2b61b9dcceb4d0f243260a4f1d6290de | 1 stars | I did not receive the product, I want to refund the purchase and get back what I paid.

[random] id=304e03576b9fa1029971df6192b4e2a4 | 1 stars | They delivered different products. I want to get the money back or the product according to my order.

[random] id=46949fe67c99678c851e7d0612138edf | 1 stars | Product not delivered and website does not provide 0800 to call for a refund

[random] id=e4a5e3642894ed4a129ef59dc09ae76b | 1 stars | They sent a product with the expiration date removed, which shows there was fraud, as it is old and expired goods. I want my money back or exchanged for new goods.

[random] id=d5744c47ea5897e4fd1d647f4c05d2c5 | 1 stars | I WANT MY MONEY BACK, THE PRODUCT WAS NOT DELIVERED! I WANT MY MONEY BACK....

[random] id=d119c526d8e0fb640a895e41efd98eeb | 1 stars | Did not deliver the product, much less a refund'),
    (29, 'Unable to rate before receiving order', 'Delivery', 'evaluate, rate, evaluate haven, way evaluate, way, product evaluate, evaluate product, product way', 83, 0.8, 1.1, 1.18, 81.9, '[nearest] id=9258b018cff95838336b62b1d0557b70 | 1 stars | I haven''t received my product yet, I can''t evaluate it

[nearest] id=d0b5b1a00b3d1eabed6ae7bcdb54db38 | 1 stars | I cannot evaluate because I did not receive the product.

[nearest] id=b04320567742a0277184bcc3fb6fc61e | 1 stars | I haven''t received my product yet!! There''s no way to evaluate

[nearest] id=9bbd192dcab4e6c835123ad3c71d0f20 | 2 stars | I did not receive my product. I cannot evaluate it.

[nearest] id=b28d6d8d181a2368fadcb36a356d3b53 | 1 stars | I did not receive the product. So there is no way to evaluate.

[random] id=4d6185694fa123f9f351e0620d59cea2 | 1 stars | Unable to evaluate a service that was not completed

[random] id=1aee8e53b79d4361a062eddce6cc6183 | 1 stars | I have no way to rate a product I didn''t receive.

[random] id=6588d98c89e1f7c5b64c20e8cc2c53df | 1 stars | I can''t evaluate it because I haven''t received it yet. 12/26/2017

[random] id=52c58b112be6091c59eaea5e5342c6ac | 1 stars | I did not receive the product and therefore no evaluation conditions.

[random] id=66258fb138e415674be685920e7b3997 | 1 stars | I can''t evaluate, I don''t know what happened!'),
    (30, 'Order not received at time of review', 'Delivery', 'product far, received product, far received, far, received, far haven, haven received, product received', 75, 0.7, 1, 1.11, 89.3, '[nearest] id=57f42ef76cd67dc7575082f526a92ab4 | 2 stars | So far I haven''t received my product

[nearest] id=2bb9b793497d3d339c9678e18909598e | 1 stars | So far I haven''t received my product

[nearest] id=f8446c277694ef3889f36cedf44daad7 | 1 stars | I haven''t received my product so far

[nearest] id=90d7983e82ffcc79214e00660a48c0b6 | 1 stars | So far I have not received the product

[nearest] id=f43eeb6bb515e7c94635efb799ac5901 | 1 stars | So far I have not received the product

[random] id=62867611f5b75cac7b7e6d0d36275b0b | 1 stars | I can''t get in touch to get news about the product.

[random] id=baf602093b35915de7d864b6bd5788fb | 1 stars | I haven''t received my product until then

[random] id=4a34058aa15db57a95e355787f8d53cb | 1 stars | So far, I have not received the purchased product.

[random] id=cd75b2b5cd72d6b7c9497fa879f1d017 | 1 stars | I still haven''t received my product when my review arrives

[random] id=d47fd880c8179e624f5bc40a8aef95a4 | 1 stars | So far, I have not received the product'),
    (31, 'Poor material or finish', 'Product quality', 'material, finish, fragile, poor, finished, quality, product material, poorly finished', 75, 0.7, 1, 1.39, 61.3, '[nearest] id=69074582b3f4c2075f387fa7df12614a | 1 stars | I didn''t like the product''s material, the finish is poor, you can notice imperfections!!!

[nearest] id=ce25f9bf9d5e96843c65a2a6a9259a84 | 2 stars | The material is not of good quality

[nearest] id=4f2d420b33665f546c373953c8dfb5fd | 1 stars | I didn''t like the product, poor quality material.

[nearest] id=074c39cb5e90578eaeb560e6f632ae1e | 1 stars | Product of very poor quality and finish.

[nearest] id=96ce46898fa3a32c728576b8bb8811d0 | 1 stars | Product did not meet my expectations, very fragile and thin material

[random] id=4932c040a933b074cb346341a5797ba8 | 1 stars | I didn''t like the quality of the pad filling

[random] id=cdba549d172925e9b9893973f80af090 | 2 stars | I found the finish very simple, just overlock. It has no hem nor an indicator to mark the middle of the sling.

[random] id=497f8e655482498f4fa9b0e264accf4a | 1 stars | Very weak product

[random] id=beca43af2351f68ef6067d91a950b9d2 | 1 stars | I didn''t like the product because it came with details in the finish and signs that they have already worn out

[random] id=60c714ed14cef913944a3147094a4742 | 1 stars | Much inferior product, poorly finished.'),
    (32, 'Exchange requested for wrong or faulty item', 'Cancellations & returns', 'exchange, exchange received, exchange product, make exchange, want exchange, wrong product, make, exchanged', 74, 0.7, 1, 1.18, 82.4, '[nearest] id=8668dc5d02f1a4d15920adc2a81c3334 | 1 stars | I RECEIVED THE WRONG PRODUCT, I REQUEST AN EXCHANGE

[nearest] id=ca95fa3ceed2ad933c1b8da7068d0efb | 1 stars | I received the wrong product, and I can''t make the exchange or return

[nearest] id=d458ea62d7d39dc3dbe056be40f5f9a1 | 1 stars | My product came in error, it wasn''t what I ordered, and I can''t request an exchange

[nearest] id=86349933ffb523f45e0be79472cb8144 | 1 stars | I have already requested the exchange but so far nothing. They sent the wrong product and now they inform me that the exchange cannot be made.

[nearest] id=6985025ef4acf302504a1446012032a4 | 1 stars | I received the wrong product. I requested the exchange

[random] id=4cea083054f558b479556c3384b68efa | 1 stars | I want to exchange and I haven''t been able to for five days

[random] id=7cabf170d8154296da4f29a7e6cd6c28 | 1 stars | Hello, I am very upset I see the wrong product, I am trying to exchange it badly with you... because when I enter the site it does not complete my request... please I need a solution.

[random] id=8736a629c7261b541b077fe623ec725e | 1 stars | I need to clarify the exchange of the defective product and I can''t register the request on the WEBSITE. In the "EXCHANGES AND RETURNS" section, it always says there is a communication problem. 
Awaiting a response

[random] id=bcf537c079d52558d8dabd13ebb4adf8 | 1 stars | The product came exchanged and they did not give me a response.

[random] id=59b036109a63f58223f7be7301299c2d | 1 stars | I need a refund or exchange because it''s defective!'),
    (33, 'Customer questions product authenticity', 'Product authenticity', 'original, product original, original product, counterfeit, replica, fake, counterfeit product, packaging', 73, 0.7, 1, 1.14, 86.3, '[nearest] id=16b614bbd16546396f233438eec03dda | 1 stars | I can say with absolute certainty that the product is not original! I am very dissatisfied.

[nearest] id=3e926ff7dea2d745980f2c2b55e00ed8 | 1 stars | The product is not original, it''s a replica.. I''m feeling like a scammer because I trusted the store''s name and got hurt

[nearest] id=5810fe496d7a44307be17b95a910172e | 1 stars | I''m not sure if this product is original

[nearest] id=b189eed9dbfcac7862dd6a873dd72b8e | 1 stars | A product was sold as original and came as an imitation.

[nearest] id=f830b7f27086cd15101f585a46e2af74 | 1 stars | This product is not original. It was not specified that this product is not original and that it is of inferior quality. It is not worth the advertised price paid. I will request an exchange and a refund.

[random] id=9bfb86d627f4880dc2149ed0e622974f | 1 stars | The product that was delivered is not an original product.  
It''s a replica of the worst quality, the kind you find at 25 de Março for 30 reais.

[random] id=704841be76891e4fed352e235aa80abe | 1 stars | The product arrived, the weather was good. 
However, I am not confident in the company. Sweet product, we looked for the company''s CNPJ and couldn''t find it, unfortunately we are not sure if the product is original.

[random] id=d7a53abb4cdb99a317c6148b751c78ee | 1 stars | Scam, misleading ad, I''m taking it to Procon. Described as pure natural green tea 100 and the ad says no preservatives or colorants. But when I received it, it was mint-flavored and contains preservatives.

[random] id=119aaef30cb8bd3117b05485b5170d5b | 1 stars | I was expecting an original product and a second-rate replica came!

[random] id=8c03437c554fc22b4a05bee22ac7c335 | 1 stars | I received the product but it is not original, and since it is a product to be ingested, I do not want to put my health at risk.'),
    (34, 'Order not received at time of review', 'Delivery', 'product delivered, did deliver, delivered product, delivered, deliver product, deliver, file complaint, did', 68, 0.6, 0.9, 1.01, 98.5, '[nearest] id=21ec5dc64d327727c6778a6b6144ab75 | 1 stars | My product was not delivered.

[nearest] id=f8bf0123fefe6782dc70551897bf12d9 | 1 stars | My Product was not delivered.

[nearest] id=e63ff43f8f083485a1327766cd7c6878 | 1 stars | My product was not delivered.

[nearest] id=2018a851a2be6345657de8f94bcc400a | 1 stars | My product was not delivered.

[nearest] id=3a76bdb3b01eca6666dc56b203afe3e4 | 1 stars | Product was not delivered.

[random] id=1e46ace89117eac87aaef4199bef620d | 1 stars | The product was not delivered.

[random] id=a2fc86280ef3c1558362f83131c4ed62 | 1 stars | The product was not delivered.

[random] id=07173afc065031e616effee81be5ad06 | 2 stars | THEY DID NOT DELIVER THE ENTIRE PRODUCT.

[random] id=a457f052b662f22472df4e01fd771a9a | 1 stars | Did not deliver the product and did not contact you.

[random] id=82fbf9697a58c2ce18017ae6cccbb342 | 1 stars | They did not deliver the product'),
    (35, 'Mixed issues with cables and chargers', 'Needs splitting', 'cable, charger, usb, cables, hdmi, usb cable, power, replace', 66, 0.6, 0.9, 1.24, 75.8, '[nearest] id=e51616707c455111510a037de120f61c | 1 stars | THE PRODUCT CAME DEFECTIVE, MISSING THE CABLE

[nearest] id=1737d7268e9e82102dd511df4e3bdf02 | 1 stars | The charger was shipped within the deadline. However, besides the product clearly not being original, it has a problem with the cable. 
I am carrying out the procedures for the refund and refund of the amount in the account.

[nearest] id=f9f941e29d04f05cac6605d2fe2bded5 | 1 stars | THE PRODUCT DID NOT COME WITH THE CABLE, SEVERAL COMPLAINTS AND NO ONE RESPONDED

[nearest] id=752a080e5d66c505118c3b1197bba0db | 2 stars | I paid for a cable and a phone charger. But I only received the charger.

[nearest] id=8b40afea38292b4a7389ecdaa9e4c5af | 1 stars | I ordered a product that came with a cable for an Apple phone as shown in the picture. They sent me one without the cable and with a pirate cable for Samsung! Ridiculous!

[random] id=693507f76c4fb85033d9ff4366e3a6dc | 1 stars | Product came with a damaged/broken plastic corner (USB cable plug), but it did not affect operation.

[random] id=63920f731a16cb9f225ff624aee9bccb | 2 stars | Different charger from the one in the photo and it''s parallel!

[random] id=62a62f2c46b85aeadbfa70396e605822 | 1 stars | The charging cable for socket and car was not delivered

[random] id=792e50b38cf1ba5421cd56ce78ee86ef | 1 stars | I bought a Belkin car charger, but when I first plugged it into the vehicle, it burned out the charger and the vehicle outlet.

[random] id=fc7eeba261cf351edc5b8ce5d3c034bc | 1 stars | I requested the charger for the tablet. Genesis. According to the seller''s information, I ordered the product, it did not fit my tablet.'),
    (36, 'Mixed issues with bag and backpack orders', 'Needs splitting', 'backpack, bag, lunchbox, bags, model, bag bought, suitcases, handle', 65, 0.6, 0.9, 1.26, 73.8, '[nearest] id=4614bfc1a35ae20fd0015adbff8295cb | 1 stars | I didn''t receive the backpack, I don''t know if the problem was with the company or the carrier. I''m not satisfied with the other because I haven''t received the product yet.

[nearest] id=547b9cec12492ca8b94c346f762e3c9d | 2 stars | I bought the backpack and received the bag.

[nearest] id=59800f125055137c475661cd350c9def | 1 stars | The delivery was slow but on time. 
But the backpack isn''t what I expected, since it''s branded I found it very simple, I didn''t like the product at all.

[nearest] id=0664b1ae3f22cf3274a3af1ae6977c28 | 1 stars | I''m waiting for the backpack that was supposed to be delivered on the 1st of the 8th and so far nothing and I haven''t received a response

[nearest] id=d731143e1b4213ce0506d1bd5e094c34 | 1 stars | A backpack of a different model than the one shown in the images was sent. I have already made the exchange request, but it was not answered. Awaiting a solution

[random] id=0f58b4e74ba6c90a914d1180358239db | 1 stars | Only the backpack arrived, I''m waiting for the lunchbox... Later I can evaluate properly... When the lunchbox arrives, I give more stars.

[random] id=1fb3c49a0ad6fb595c87c0d376fbcf21 | 1 stars | Only the lunchbox came. The backpack is missing.

[random] id=c5767ad0830baa9e28e6381130754901 | 1 stars | I BOUGHT A BACKPACK FROM MOANA AND RECEIVED IT FROM MARSHA. WHAT A HASSLE...

[random] id=1489ef235189b9e5e1a9d4308bf228bd | 1 stars | I bought two backpacks, received only one, Christmas is coming and so far nothing!

[random] id=b603ba63233549f0cb666c5ed14c5b95 | 1 stars | Mine had a zipper, this one belongs to the she-wolf'),
    (37, 'Order not received at time of review', 'Delivery', 'receive did, receive, receive didn, did receive, didn receive, receive received, did, received far', 62, 0.6, 0.8, 1.16, 83.9, '[nearest] id=83196ba4246506a2b12585e6594a2b64 | 1 stars | I did not receive

[nearest] id=08c1690c6c4f85014de482c9ba1c8e03 | 1 stars | I did not receive

[nearest] id=25aa9015efadcd1123a8239124864e7c | 1 stars | I did not receive

[nearest] id=a7859d30ae267221061361252a2c38b3 | 1 stars | I did not receive

[nearest] id=515f9b87972d61cb787cc44fa41eeddb | 1 stars | I did not receive

[random] id=e01e5c02e0ca0249c1a2b66a9834afd8 | 1 stars | I did not receive

[random] id=a6c39bd044422faef7531ba4052ddafb | 1 stars | I did not receive

[random] id=9e8a2a561d3346bc8d093dfc4395a5f3 | 2 stars | I DID NOT RECEIVE

[random] id=34d15f106151a226869674fcbbf4375b | 1 stars | I''ve already given you such a warning and so far nothing

[random] id=255c11650ef50f1a5468292073eec8e0 | 1 stars | Received as expected'),
    (38, 'Delivery tracking missing or inaccurate', 'Delivery', 'tracking, track, tracking code, code, tracking delivered, product tracking, tracking says, track product', 61, 0.6, 0.8, 1.18, 82, '[nearest] id=14e7eda6b5534890d796b2c08edf3ae4 | 1 stars | Product was not delivered and the tracking website says it was delivered

[nearest] id=6ebace74b0965bb630b8ee3dab25957b | 1 stars | It is showing as delivered in tracking, but the product was not received. I am still waiting.

[nearest] id=b49c7b2027aa75d9968d5e98865ca43b | 1 stars | I bought the product and so far it hasn''t arrived and I can''t get a proper tracking

[nearest] id=a6e716b7e64ef6d75ebdee9ca8d965ce | 1 stars | I haven''t received my order and it has already shown through tracking that it has been delivered and still nothing.

[nearest] id=e69adf36c1c6d17e2040e696fc8effc5 | 2 stars | In tracking, it delivered my order to the recipient but nothing has arrived at my home so far

[random] id=209a90c3fd2fe7502c8b78e67dfdb9fa | 1 stars | I checked the post offices, the product was not posted, I received no response about it. Total dissatisfaction, awaiting a response! 
Note: The tracking code has already been posted
But it is cold

[random] id=d2eaba9eccdc0ff46d4daa5007bb6719 | 1 stars | I count for delivery and send it by mail, since 12/26 I can''t track it and the mail doesn''t give me a position, even though I bought the product from you, so you should also check if it arrived...

[random] id=378b4c91b5d825b2b05df4323bbd20e9 | 1 stars | I paid for a shipping fee where deadlines were not followed; the tracking information only showed an unforeseen event, and the lack of information shows the company''s neglect of the customer.

[random] id=356159cb6a1003f8eb167f52df6ca3df | 1 stars | To this day I haven''t received the goods, and when I go to track the delivery, the data is not updated; in short, I can''t find out anything about the delivery.

[random] id=e187f41ff8aaeff894af2ddbe19d683e | 1 stars | I didn''t receive my product and they only updated the tracking after the delivery deadline ended. The courier lied saying I refused to receive it. 
I want my money back, including shipping.'),
    (39, 'Fewer units received than ordered', 'Order fulfillment', 'lamps, lamp, lamps received, bulbs, led, fixtures, yellow, bought', 60, 0.6, 0.8, 1.38, 61.7, '[nearest] id=a64b9bd655606074497a67e9fbbad4cb | 1 stars | I bought three lamps and only one arrived...

[nearest] id=81e21d87811fe8d3c91bfcb1a89a5b3c | 1 stars | I bought 3 lamps and received only one.

[nearest] id=31e7055887f614e3477ff11b4ebd5054 | 1 stars | I bought two lamps and only one came.

[nearest] id=1b366972d75499f23c14dd70089f775e | 1 stars | I bought THREE LAMPS and RECEIVED ONLY ONE!!

[nearest] id=9381a9affc9d901498e8f59da637d9d1 | 1 stars | I ordered 3 lamps and have received only 2 so far. I have already complained to the delivery person, but I still haven''t received the lamp that is missing.

[random] id=383f00506d1311de9398a032a2b78aa3 | 1 stars | I bought 3 lamps, received only one inside the package even though I signed the receipt. For the first time in my purchases with Lannister, I am having problems. I am waiting for a solution

[random] id=a50f5b9012d4f21f54d6566e0cebcee8 | 2 stars | When I went to install the bulb, the screw broke, so I glued it.

[random] id=32c6b390e3901dae8cd0963cdd6bebd7 | 1 stars | I bought two lamps but the packaging only had one unit. I am waiting for the company''s response to resolve this issue

[random] id=fba76d26ed5182660cc2a3c0d4d32330 | 1 stars | I purchased 3 pendulum lamps and only one was delivered. I am waiting for a response from when the other two will be delivered???!

[random] id=a3c15f189350a6a85dacd6871925ded2 | 1 stars | I bought the lamps and they were not delivered'),
    (40, 'Order not received at time of review', 'Delivery', 'product received, received product, received, product, advance received, product say, unfortunately received, product unfortunately', 60, 0.6, 0.8, 1.2, 80, '[nearest] id=68854e50b649cc8afd0a2f7b360e48b2 | 2 stars | I have not yet received the product

[nearest] id=b085317db08b64d8f36cbcc729b1aa20 | 1 stars | I have not yet received the product

[nearest] id=d2dec0f33eb8b8ce57bf756953b45f3d | 1 stars | I have not yet received the product

[nearest] id=a68456b8a4a3503a437925c4c09dd8f8 | 1 stars | I have not yet received the product

[nearest] id=896ab188ffe4b1249ef5c7a7a70479db | 2 stars | I have not yet received the product

[random] id=dfb5e52018aa9f1927a51d2039d25d38 | 1 stars | I have not yet received the product

[random] id=23561c6a3b95b6113ef1ab94319976bb | 1 stars | I have not yet received the product

[random] id=dfb5e52018aa9f1927a51d2039d25d38 | 1 stars | I have not yet received the product

[random] id=686edd45d80abbb623cf146881941935 | 1 stars | I have not yet received the product

[random] id=f9c1a71690bf7288861804ece5383ea1 | 2 stars | I have not received the product yet'),
    (41, 'General praise or criticism without details', 'No specific issue', 'liked, recommend, didn like, recommend good, bad, highly recommend, recommend didn, highly', 60, 0.6, 0.8, 1.38, 61.7, '[nearest] id=2e1da3cdbb12ba8276c370ece3bd754b | 1 stars | Very good, I liked it

[nearest] id=2f195156e6aced30d4c2f000d6d6df23 | 1 stars | Very bad, I do not recommend it

[nearest] id=aa378f267344354b25d24f709dc712b0 | 2 stars | I liked it and recommend it

[nearest] id=b8fab172a4c5588e3a435f451e4c911f | 2 stars | I liked it

[nearest] id=9ed428c8803020d1a744320f920adade | 2 stars | I really liked it

[random] id=2097425ef29affed2f88d144c5cc1fbf | 1 stars | you and very punctual

[random] id=fc2fef694db6a15268ef8d653a586821 | 2 stars | Very good!

[random] id=896b97b6da69a825ce1dbcf3f0686f10 | 1 stars | I liked it and recommend it!! 
It''s trustworthy!!

[random] id=d2dc8c53afa7ba932d84fa1589e5adb1 | 2 stars | very good.

[random] id=65cbca80d9399a823da58ce07ab2357c | 2 stars | I do not recommend it'),
    (42, 'Product differs from listing photos', 'Product listing', 'photo, different, different photo, photo product, match, product different, product photo, images', 59, 0.6, 0.8, 1.31, 69.5, '[nearest] id=7c7b4242a6578c4ee68fae9219d2f0f8 | 2 stars | The product looks different from the photo

[nearest] id=a1c2afbaa7876791a0751f94f9e5186f | 1 stars | Product different from the photo.

[nearest] id=f5aae70ed57d8f255a28fc232aacaa50 | 1 stars | The photo shown in the offer does not match the product, very poor quality, and the product looks very strange

[nearest] id=6a3ee648ba5374bb94e2f95361cac89e | 2 stars | THE PRODUCT DID NOT MATCH THE ILLUSTRATIVE PHOTO. 
I WAS BEWILDERED.

[nearest] id=c66bbfcd266acc1a20a9afb313d1697e | 1 stars | The product is not the same as in the photo, very different, I hated it.

[random] id=7e14d7e57165a8bc9fa0a92560b34b1a | 1 stars | The product does not look the same as in the photo, it came WET and had a very strong smell. I would not buy it again and much less recommend it

[random] id=929891cbd2bb9286479723674fb08fcd | 1 stars | Product inferior to the photo, tips that came are not compatible with the product

[random] id=8eac7eee5652b4d635d31fdbe99259ef | 1 stars | The product I ordered doesn''t match the photo, worse is sending the customer a sealing rubber which you pay for 3.00. It''s a pull

[random] id=b2cd7725f36f7856dce3fb1dede995d5 | 1 stars | Different product photo, poor quality.

[random] id=1e50ddb7864b1a9b8429ea51580a4681 | 1 stars | A product far inferior to the images, the grass came all shredded and shedding the fibers !! 
I just didn''t return it because of the urgency to use it.'),
    (43, 'Order not received at time of review', 'Delivery', 'arrive product, did arrive, product did, arrive, did, did come, arrived product, come product', 58, 0.5, 0.8, 1.07, 93.1, '[nearest] id=8fc549cec19180e1ad9d2bd70313b070 | 1 stars | the product did not arrive

[nearest] id=f7ddca0a3f78ea769f4418ec2044658a | 1 stars | the product did not arrive

[nearest] id=4a809ddd49bbebe893c34ee5b4f7fbaf | 1 stars | the product did not arrive

[nearest] id=92e49e5d5ea4a8aa76c10fcf0fd90350 | 1 stars | The product did not arrive

[nearest] id=7e72034d7268eed5bd3ce38af16b385c | 1 stars | The product did not arrive

[random] id=9b5d97aab1ca23bcdb2bd90db2c11f37 | 1 stars | My product I bought along with this didn''t arrive

[random] id=b434b9258ba57e52ed3586a0dd0d397e | 1 stars | Product not arrived

[random] id=20601becaea6981113b33148358569c1 | 1 stars | The product did not come full

[random] id=e3e1d48d963d615dc1237d25761731b9 | 1 stars | Product not received yet

[random] id=c94809e89226a5e7577492989bccc63a | 1 stars | Product not arrived'),
    (44, 'Order not received at time of review', 'Delivery', 'delivered product, product delivered, delivered, delivered products, response product, product, products delivered, work product', 57, 0.5, 0.8, 1.04, 96.5, '[nearest] id=0ccfc62cda902e61bf8dcbc81f24086b | 1 stars | Product was not delivered

[nearest] id=e3e597d97410bab66a74db8a2c9f259b | 1 stars | Product was not delivered

[nearest] id=cc0d94987085854c29ad5c5f50c85fd5 | 1 stars | Product was not delivered

[nearest] id=64721f0e2696f971f96863cdc04372d0 | 1 stars | Product was not delivered

[nearest] id=b520527d592007e61f7253b2b19b3f18 | 1 stars | PRODUCT WAS NOT DELIVERED

[random] id=0570191b4e3a1b138fe9b46b01469791 | 1 stars | Product not delivered

[random] id=7ff39d792f2eb013303e6610ce8e82e1 | 1 stars | Product not delivered

[random] id=b9a02d6ca9738b0c79897993403497c9 | 1 stars | Nso delivered all products

[random] id=ab64f3e50e3925616337862810735bc4 | 1 stars | Product not delivered due to store error

[random] id=361001c4649331f738b14d63183d259c | 1 stars | delivered product does not work'),
    (45, 'Fewer units received than ordered', 'Order fulfillment', 'kits, kit, kits received, received kit, bought kits, kit received, kit arrived, units', 57, 0.5, 0.8, 1.14, 86, '[nearest] id=ad830c3df49c3b74fed8dd582b71f4b2 | 1 stars | I bought 2 kits and only received 1.

[nearest] id=c8ec96c2cbcc3235afa2088ce2550c93 | 1 stars | I bought two kits and received only 1

[nearest] id=1e972e14bb9d496fef92eddd3dce4cef | 2 stars | I ordered two kits and only one arrived, the other didn''t arrive

[nearest] id=369c12054baf08c6c1e7ccf1a0fc3988 | 1 stars | I bought and paid for two kits and only received 1

[nearest] id=fb83e6cb1e56797aacaeb0686c9202b2 | 1 stars | I ordered two kits, only one came, besides I paid for both

[random] id=a7ae31811cf207828084737d77523b28 | 1 stars | I bought 3 sets, only 1 came

[random] id=b7e81845f669bf4ec63695b72d7c65a3 | 1 stars | I''m worried because only one of the two kits I bought arrived; I would like more information.

[random] id=38edf79a9478af15f6be3402520167d7 | 1 stars | I placed an order with 2 kits for two cell phones. I paid for both and only received one.

[random] id=f33586315568c6ae4b298fbcc6274ddd | 1 stars | I only received one kit and the status shows I received both but not

[random] id=be8fdfb6db68c5719625577046961de4 | 1 stars | I bought a kit with 2 products and only 1 product was shipped! I did not get a response to solve the problem.'),
    (46, 'Different reasons for not recommending seller', 'Needs splitting', 'recommend, don recommend, don, recommend far, recommend did, recommend haven, recommend product, wouldn', 55, 0.5, 0.7, 1.22, 78.2, '[nearest] id=0fee35b75bb8c476d5997c8c067a9d45 | 1 stars | I don''t recommend it because, instead of delivering the product I bought, they gave me another.

[nearest] id=01807c8e1ba496f66f53b872ab866b1b | 1 stars | I do not recommend it because I received a different product than the one requested

[nearest] id=d5d56810d52dbdac5638ac49bb03934c | 1 stars | I don''t recommend it, I didn''t receive the product I bought, they sent another product and no one solves it, it''s junk in the store, don''t buy it, it''s disrespectful to the consumer, I will never buy from this store again.

[nearest] id=116cda74b3e3eea41fe0b94d95050cb2 | 1 stars | I do not recommend it. The product was posted long after payment was proven.

[nearest] id=8dae82a53c3c615263a881b747d45b3a | 1 stars | I do not recommend it, so far I have not received the product.

[random] id=30ca86c00c0eedaf6ea08a6261404cc2 | 1 stars | I still wouldn''t recommend it because I haven''t received the product

[random] id=716db2217866eedf84772dbab6536e0e | 1 stars | I do not recommend it because so far my order has not arrived

[random] id=6e14cbad18c9f7cdb6eccd76aee6b175 | 1 stars | I don''t recommend it, irresponsible people, they just want to inform you what happened, so far I haven''t received my Notbook

[random] id=8578d84d76d2815161d147c1bb348829 | 1 stars | I haven''t received the product to this day, so I don''t recommend it.

[random] id=2f1a4863c07e6cc0d9cc966ac127ba2f | 1 stars | I do not recommend it, as the product did not match the description on the site. Due to my lack of time and excessive bureaucracy for the exchange, I ended up not replacing it and ended up at a loss.'),
    (47, 'Delivery delay', 'Delivery', 'long, took, time, delivery time, long delivery, delivery took, long time, took long', 55, 0.5, 0.7, 1.35, 65.5, '[nearest] id=0995741bb8ec3ea17be2e39d384a3a5b | 2 stars | Delivery took a long time

[nearest] id=6c05e9a8437ceaf85a6da5f02729fecf | 2 stars | DELIVERY TOOK A LONG TIME

[nearest] id=3b3281d06d8ec237c3e2b4e7289ca9d2 | 1 stars | It took a long time to deliver.

[nearest] id=9e4ad13c3450de5ed5bc95d356dc6544 | 1 stars | It took a long time to make the delivery.

[nearest] id=fbd9cc5a7770c84243e9701ac9ac2309 | 2 stars | Delivery taking a long time

[random] id=18b759902d50cc4b835b7d65e1f293c1 | 2 stars | Very long delivery time.

[random] id=5c37d7ba6ef2f031c34bb4fda3454018 | 2 stars | It took too long to deliver

[random] id=8b592f04ffb1115da4b08205a4f0f3b1 | 1 stars | long delivery time and not on time

[random] id=47f3961ddbc91e07bd55fc4cdd11f9af | 1 stars | It took a long time to arrive

[random] id=a5db6f896a16fc5564ec7a6f87ea34ba | 1 stars | Because it is another company, the delivery time is horrible'),
    (48, 'Parts or items missing from order', 'Order fulfillment', 'missing, incomplete, incomplete product, product missing, missing product, item missing, arrived incomplete, missing waiting', 52, 0.5, 0.7, 1.25, 75, '[nearest] id=161a5fbb76adb8ba80008e5053308b79 | 2 stars | The product arrived incomplete

[nearest] id=2275289f8c8b766d77b1d501f40a93cb | 1 stars | a product is missing

[nearest] id=0afdaef42f4cef6492069412f42443d3 | 1 stars | I received the product incomplete, 1 item was missing!

[nearest] id=583bb67c7800704e4f9bc32459d7aecf | 1 stars | Product came incomplete

[nearest] id=082e7b174bb2d222022d8a403da0f399 | 1 stars | My product arrived incomplete, one product was missing, the whaite. I am very upset.

[random] id=f87e60d60e2e4f3e9e761a395a73fc56 | 1 stars | Missing item described
Call me 34 99978 4951

[random] id=faf7d1f8c50686c22302a6a3974759e4 | 1 stars | Product must have been lost

[random] id=a3fa96294416b92f0262eb425fe3364b | 1 stars | One of the pieces I bought didn''t arrive, it came in an empty box, but the other one came in handy.

[random] id=34a485b22b484f5a87f18a809dab384a | 1 stars | I would like to receive the complete product, it''s very bad if you end up with an incomplete product.  
I would like an answer.

[random] id=e8fb055a8a09e65fdfc2cd9fe69ec03f | 1 stars | Missing a red formula cart'),
    (49, 'Order not received at time of review', 'Delivery', 'received haven, haven received, haven, received far, far haven, received, comment, far', 49, 0.5, 0.7, 1.12, 87.8, '[nearest] id=7230a29ce2d4376fe9ab010db8282f8b | 1 stars | I haven''t received it yet

[nearest] id=484fd29f3983ccbef7ef6cb1f029b552 | 1 stars | I haven''t received it yet

[nearest] id=b16f8ba8d2a8677c090ae8f36d095db1 | 1 stars | I haven''t received it yet

[nearest] id=e7ec91096009b3bc32019b508a0893c2 | 1 stars | I haven''t received it yet

[nearest] id=2f010dd9756cdb63b299f1d2d7dd4da3 | 1 stars | I haven''t received it yet

[random] id=7d9c53a44612548c0e75b86be4fccfca | 1 stars | I haven''t received it yet

[random] id=389af6498fb68aa7cfc08d1fb356f57f | 1 stars | I haven''t received it yet

[random] id=de726e8f6515c4b974fae145e795d0dd | 1 stars | I haven''t received it so far

[random] id=dda38806e96109cfce587a1b71a4d76d | 2 stars | I haven''t received it until today

[random] id=5cdb727553ffc1ea4a64c153e11f3167 | 1 stars | I haven''t received it yet, nor was I warned that I would be late'),
    (50, 'Mixed issues with towel orders', 'Needs splitting', 'towels, towel, set, dish, fluffy, sets, dish towels, colors', 49, 0.5, 0.7, 1.29, 71.4, '[nearest] id=7c099f4f3aaed02d96b417fe57fe3596 | 1 stars | I returned the towels because they were not what I expected regarding product quality, delivery and assistance from Baratheon are congratulations, so I bought other sets of towels

[nearest] id=cba08e7be96042523ad398e798454645 | 1 stars | Look, the towels are not what I expected, I found them far below the quality I expected.

[nearest] id=8748bf554db3d38bc6499959921be700 | 1 stars | I DIDN''T LIKE THE QUALITY OF THE TOWELS, I''M REQUESTING A RETURN

[nearest] id=1b9e9fd24f1b77defa3da16f03f26531 | 1 stars | I bought Karsten towels and received a set of towels of very poor quality, I need to return this item.

[nearest] id=f2a5233ca6b6c1194aa263002c2cbb0c | 1 stars | Good morning, the towels are of poor quality, super thin, they even look more like a floor cloth.

[random] id=3fcdc59670b97dcbf747e0a9d6888fd4 | 1 stars | Very poor quality product, described as a fluffy towel, but there is nothing of fluffy

[random] id=85044344a28408d8fc9224b1f597c8ec | 1 stars | I bought the thermos bottle, and a towel set of 10 towels, but only the bottle arrived, so far nothing from the towels....... I really want a return please

[random] id=94962129a8a433990afee6b59d598fe1 | 2 stars | I liked the bath towel set I ordered, but it came with two sets of the same color and I had ordered one set in wine color and another in blue.

[random] id=50159d6f192b0273ebea2d9e1382640c | 1 stars | Well, I bought a set of 8 bath towels, each of different colors, but actually 3 came in green, 3 orange, and 2 white

[random] id=c97fb5cf98a771ef49010952af3949d6 | 1 stars | I bought two towels and received only one.'),
    (51, 'Size or dimensions differ from expectations', 'Size & fit', 'size, smaller, measurements, cm, small, bigger, tall, different size', 49, 0.5, 0.7, 1.37, 63.3, '[nearest] id=eeedf1e8a64808850860aface48783bf | 1 stars | I received the product, but the size was not appropriate.

[nearest] id=ab62d142ee277026400f4201da36cedc | 1 stars | The product description on the website does not match the size of the product received.... very small .....

[nearest] id=d2266a74fe69768accd1817f6001238c | 1 stars | They sent me a product with a much smaller size than advertised. I requested an exchange.

[nearest] id=9e3f609364479ecc228cf38239029219 | 2 stars | The product arrived as requested, but it didn''t fit because it was much smaller than the standard sizes. I need to exchange it for a larger size.

[nearest] id=97e128c1f6c5237e418f577aea822340 | 2 stars | Product arrived on time, but did not arrive in the correct size. 
I tried to contact you for an exchange or return and received no response.

[random] id=3d2d368327c6f17ad76d8ac4637df1fb | 1 stars | The measurements listed on the website differ from the product delivered.

[random] id=65172425abbfdcccee4d4f399e85006d | 1 stars | I received the product I ordered. It didn''t work because I asked for the wrong measurements provided on the site. I requested an exchange for a smaller number. They didn''t pay attention to me. I requested cancellation. If that''s not possible, I''ll be at a loss.

[random] id=65e5e0396daf89b147152d2e1b23b958 | 1 stars | Although the product arrived on time, the measurements did not match what was stated on the website under "Technical Data." What was meant for decoration simply made the furniture look ridiculous. I will return it!

[random] id=0cbb6c4a0dd218723fa235bf6941308c | 1 stars | The size is small and I noticed later that the ad doesn''t highlight the product''s dimensions. Leaves much to be desired

[random] id=81aae8ed71e002e1b101c896312e33a3 | 1 stars | The product is not what I imagined I want to return it too small, I can''t see anything'),
    (52, 'Delivery deadline missed', 'Delivery', 'delivery deadline, deadline, meet, met, meet delivery, did meet, delivery, deadline met', 48, 0.4, 0.6, 1.23, 77.1, '[nearest] id=7c2e917552dbdab306e4a4488752f928 | 2 stars | DID NOT MEET THE DELIVERY DEADLINE

[nearest] id=30e18ccf837093149a4f17dc1360a1ce | 1 stars | Did not meet the delivery deadline

[nearest] id=c932de1400e4fbc60d1e91a6780ff43d | 1 stars | Missed the delivery deadline

[nearest] id=db398c0ddf7b63f9ec7e07a246940d4b | 1 stars | Delivery deadline not met.

[nearest] id=6bb17113a061e2e8bb65b706278b4d75 | 2 stars | Delivery deadline was not met. Order has not arrived yet.

[random] id=bd9b3ed570ae0c9ea4f1925edce64335 | 1 stars | Unfortunately, the company works with the Postal Service, which never meets delivery deadlines.

[random] id=7cc3d78254a965b81c30140b85649d66 | 1 stars | Did not meet the delivery deadline.

[random] id=083cea852e4bef40b5d4d436da1fc8ef | 2 stars | The delivery deadline was not met and I only bought it as a gift for a mother who is about to have a baby. I only bought it through the website because of the delivery date 05/19, there will be delivery without the bag.

[random] id=2c74e9b846eeb175c36f4e5fd9f92eb3 | 1 stars | It missed the delivery deadline, it took a while.

[random] id=47479f9482563d40ca3102c5e82e01aa | 1 stars | Not meeting the delivery deadline'),
    (53, 'Item sold while out of stock', 'Stock availability', 'stock, product stock, available, sale, didn stock, stock waiting, product sale, saying', 46, 0.4, 0.6, 1.13, 87, '[nearest] id=59a1357a4105a1f2975192c4bda4f02e | 1 stars | The store canceled the purchase due to the product not being in stock

[nearest] id=a99398265d51c04bb88a0085837f0bb7 | 2 stars | The purchase was made, but upon checking the order details, the product was out of stock.

[nearest] id=0fc8d70eb24bbbf348a9ac736fc7329f | 1 stars | They presented a product they did not have in stock

[nearest] id=d9964e0f60c8bf699f9f1d73ebdaf97d | 2 stars | The seller offers a product that is not in stock.

[nearest] id=76be8253fb9258cdd4c1210a6dfe9503 | 2 stars | IT TOOK TOO LONG TO INFORM ME THAT THE PRODUCT WAS OUT OF STOCK.

[random] id=0e78e53b34bbdb054bc13e8c1a4bfc77 | 1 stars | I bought the product and after 45 days, the American store sent an email saying: Due to a discrepancy in the partner''s stock control system, it will not be possible to deliver the product

[random] id=592d644e28c8f43cbc8995cb59f8affa | 1 stars | The purchase was made 2 installments and neither was the product delivered on time due to lack of stock. If there was no stock, why offer the product for sale.

[random] id=6f3b92bc69cad12ef6c9f9e1d4768c44 | 2 stars | Product was out of stock and the company did not check.

[random] id=2b71e8a9e3504135797db1f6c89305c5 | 1 stars | I received an email saying it would not be possible to deliver the product because it was out of stock. I am waiting for the credit to buy at another store

[random] id=d1503a05329ef98a5abb0d7e8c9da8a8 | 1 stars | This store sold the product, but there was no stock to deliver'),
    (54, 'Exchange or refund pending for wrong or faulty item', 'Cancellations & returns', 'defective, came defective, product came, arrived wrong, product arrived, return, doesn long, exchange doesn', 46, 0.4, 0.6, 1.2, 80.4, '[nearest] id=ba69f69a15cb6150534acdffbcb4e731 | 1 stars | The product came defective. I requested delivery and received no response. 
Horrible

[nearest] id=f6573c0fe9c666549222e97cb9ada250 | 1 stars | The product came defective... I have already requested an exchange but have not received a response..

[nearest] id=b565b32a2cb55a4af81c4b03057e93ca | 1 stars | The product arrived wrong and I still haven''t been sent back to make the exchange.

[nearest] id=9325dc8071e925fe198df567ad98a265 | 1 stars | Product did not come as described in the listing and one of them came defective. 
I request the refund.

[nearest] id=0c4648b0b619f877a57bc44ff0121f1c | 1 stars | The product arrived incorrectly. Which is an inconvenience since I had several problems with delivery.

[random] id=4b91d4fdd1be030eb91488f26c70fbd4 | 1 stars | They did not send the correct product and I am still waiting for a return response!

[random] id=954f5cd113cd5b0d23fed2cd1a848564 | 1 stars | The product arrived wrong, I had no support for exchange or refund, unfortunately I will have to file a lawsuit to resolve my problem

[random] id=b334103172aac2a8dd943396a93eaa7c | 1 stars | The product came out wrong. I complained to the company and am waiting for the solution

[random] id=67813af101b9a11041225098c3864529 | 2 stars | Unfortunately, the product came defective, the media is corrupted.... I lost the exchange because I disabled the packaging without testing first, which leaves me unable to exchange it...

[random] id=e4375aa2a373d2e148a8fe30629dfde5 | 1 stars | It arrived late and broke within a week. I contacted the seller for reimbursement, but they did not authorize the return but the repair, sending me an email giving me only a 2-day deadline.'),
    (55, 'Order not received at time of review', 'Delivery', 'merchandise, received merchandise, receive merchandise, waiting merchandise, merchandise waiting, merchandise received, need merchandise, merchandise did', 45, 0.4, 0.6, 1.09, 91.1, '[nearest] id=2627e017da1c7aa18211876ff1a8e5c9 | 1 stars | I HAVE NOT RECEIVED MY MERCHANDISE YET

[nearest] id=8d75bdf8cac595776ca67ff9fe974564 | 1 stars | I have not yet received my merchandise

[nearest] id=48266562367476a51b690bc3f67a0de6 | 1 stars | I have not yet received my merchandise.

[nearest] id=fd1799ec3102ccc8a85761733fd1bfb3 | 1 stars | My merchandise hasn''t arrived yet

[nearest] id=dca4d21dee0c4ba0728861ef22335311 | 1 stars | The merchandise has not arrived yet

[random] id=5907db64dd9ab47d9058b074db27457b | 1 stars | super overdue merchandise
I do not recommend

[random] id=9e39a99c95041f18803893fc34d51581 | 1 stars | I am waiting for the merchandise, which left RJ on 02/27 and has not yet arrived. When tracking, I identify that the merchandise has been in transit for 26 days and did not arrive at the location indicated in the tracking.

[random] id=f1e7a7193d6bf6c82fb05e7965d6f8eb | 1 stars | I couldn''t contact the store, unfortunately the registration shows that the merchandise was delivered, to whom? There was no service for the sale!

[random] id=f28281373ab8815bafafe371218f02ce | 1 stars | The merchandise was not delivered. I contacted you on 05/22 and informed you that the merchandise would be returned to a city in Paraná. I requested a refund of the merchandise.

[random] id=88a70b345e2babbf375c6aef3348113c | 1 stars | I did not receive the merchandise I bought. I received another Product.'),
    (56, 'No clear update on order whereabouts', 'Customer support', 'position, need position, like position, know product, need, position delivery, product like, know', 44, 0.4, 0.6, 1.11, 88.6, '[nearest] id=97414d1c7068513bbafd5e68a0e4145e | 1 stars | I would like a position because my product did not arrive

[nearest] id=a0291a9e068b9cf09d890fc9061cdd48 | 1 stars | So far, I have not received my product. 
I would like a position on the delivery.

[nearest] id=5ddc8819694d30d2b784f813f52a24f8 | 1 stars | I want to know where my product is that I still haven''t received !!! It''s taking a long time!!

[nearest] id=b5e71e87bfbbcd2a826b9610bac99680 | 1 stars | I did not receive my product nor a position about it

[nearest] id=723ae1492d411c53ce5e9b7ce23ab8e3 | 2 stars | I still haven''t received my product, they can''t tell me where it is, and it already took too long to arrive.

[random] id=a7f2f9cb354e0ad971dfc44d58d48e2a | 1 stars | I haven''t received the order yet. I can''t find a position through store crawling.

[random] id=5049a2121084e22d9a3b9717fd08fd99 | 1 stars | I need a position because I did not receive the same.

[random] id=334ef57aef68266ecf98a925b072d0a2 | 2 stars | Delivery was scheduled for the 16th. Then, postponed to the 23rd. And to this day, the product has not been delivered. 
I want a position from the company regarding delivery or the purchase refund.

[random] id=514a7f033c82d8c49decfd331c0509f7 | 1 stars | Where is my product

[random] id=90fdf0d26600c67b9b2755e273b03874 | 1 stars | So far, I haven''t received the product I bought to give to my daughter, when I call, no one knows how to give me a position and I lost my money.'),
    (57, 'Parts or items missing from order', 'Order fulfillment', 'baby, comfort, base, stroller, kit, car, crib, included', 43, 0.4, 0.6, 1.26, 74.4, '[nearest] id=3450ec3bbabeb09a08b00fc72da87a30 | 1 stars | Good afternoon.  
I don''t get all the products missing the baby comfort and its base. 

Awaiting a statement

Thank you

[nearest] id=173a3726fb0b4e5a83412b1abc8ffa6e | 1 stars | I bought a kit, stroller, baby comfort, and a base for the baby comfort; only the baby comfort and the base were delivered. In the status of my order, it looks as if the merchandise, "kit," had been delivered.

[nearest] id=39f59fcdcf501a404fea753997eb1a50 | 1 stars | Only the comfort baby base arrived

[nearest] id=ea1f7fc480b042a3bb7239452fb105be | 1 stars | My merchandise hasn''t arrived, the comfort baby base included in the kit hasn''t arrived yet.

[nearest] id=daef83927ba1c9c0fd7cd8ba3fdc978e | 1 stars | I bought a base kit + baby comfort and only received the base.

[random] id=89df5cf97334599a1435b163e28e000b | 2 stars | I bought a baby comfort and a stand to put in the car, but I only received the seat, the stand didn''t come.

[random] id=258733928e25312b3753269c3978f264 | 1 stars | I bought a stroller and baby comfort kit, only the stroller was delivered, I''ve been contacting Lannister and Targaryen stores by email for 3 days, so far not even a single return email.

[random] id=041ca1485c64e43e54508b677def4a24 | 1 stars | I bought a kit consisting of a baby comfort car and a base, they only gave me the base and no news about the baby comfort, the item I need most, they didn''t send. And they didn''t sell it as two different products.

[random] id=3f8713b681e14499e7ca2700da8b750a | 1 stars | The purchase hasn''t arrived complete; the crib kit still needs to arrive.

[random] id=1a80cf20af6f8d8aab84119d4af30dde | 2 stars | I didn''t receive the comfort package, only the base. Why didn''t they deliver it to me?'),
    (58, 'Mixed issues with hair care orders', 'Needs splitting', 'shampoo, ml, cream, thermal, bottle, comb, treatment, hair', 42, 0.4, 0.6, 1.17, 83.3, '[nearest] id=f323e495e4373d58d0a920e8e29451d1 | 1 stars | My product was delivered incomplete. I bought two shampoos and only received one.

[nearest] id=ecb1653e6e57ed0c87b10b0276a42933 | 1 stars | I bought a 1L Revlon shampoo and a 300ml Revlon shampoo arrived, even though I bought and paid for the 1L shampoo

[nearest] id=88a43f9fe59bfe89eaf41c800d74925e | 1 stars | On the site the shampoo is like 500ml and a 300ml one arrived... This is misleading propaganda

[nearest] id=a5f9ade8de727e28dbfb7a2ac9b31a52 | 1 stars | My treatment tube arrived damaged, and besides not being sealed, it came with the amount of product too small, missing about 200 ml.

[nearest] id=ee44f72246196bd582123578852212a1 | 1 stars | After waiting another 15 days, finally the order arrived, I bought a product with a quantity of 1,000 ml, 
I received one with 300 ml.

[random] id=f6bd30507432b232ab17e29e33efbcbb | 1 stars | I bought 2 products, one Botox is a moisturizing cream. The moisturizing cream came in a lump, they removed a good amount of cream. The Botox came right.

[random] id=5d50c6ae6b5209402b36473dbad11740 | 1 stars | I didn''t like it, they didn''t give me an explanation, I bought one product and another completely different one came, in the picture it doesn''t show whether it''s 1 liter or 500 ml

[random] id=441b3bf8865b17d39cfc43f3a4508144 | 1 stars | I bought a shampoo and a beard comb, they only sent me the shampoo and so far nothing from the comb... I''m really upset and if they don''t send me my request correctly, I will go to court.

[random] id=9f81320bfd9e32a620993637b8cce53b | 1 stars | Look, I bought 3 hair products 
And only 2 arrived. Interesting that I paid all together
They should be packed and shipped together. 
Because they''ll do that to me. I always buy from you. 
Where is my other comp

[random] id=a5fd451e89e09a05472f66a53df44db1 | 1 stars | It gave the impression that the bottle was larger, meaning the traditionally sold bottle is 350 ml.'),
    (59, 'Delivery delay', 'Delivery', 'delivery delay, delay, delay delivery, delivery, delayed, delayed delivery, delivery delays, delivery delayed', 42, 0.4, 0.6, 1.31, 69, '[nearest] id=7d8d252cc0ae002b13db033ec1cd9dcb | 1 stars | Delivery delay

[nearest] id=7ba96f95841f5317463f8a4bba91a879 | 2 stars | Delivery delay

[nearest] id=b02ae085148e5e1eb6b11142ea9c653c | 2 stars | Delivery delay

[nearest] id=0fc42b14539f4177f534382d69d82d3c | 1 stars | Delivery delay

[nearest] id=733367df45412cb97e74fdcc0c011c22 | 1 stars | Delivery delay

[random] id=18215615f60e6771c00faaaa1ade4cea | 2 stars | A delay in delivery

[random] id=f065fc6c8703c41424e316207f5261af | 2 stars | Delay in delivery

[random] id=72d2265ae82777f585f2a2ccb58c3a69 | 1 stars | My delivery was delayed 13 days 0% support

[random] id=f6113199cd352db89c5a7e59b903d549 | 1 stars | Delivery super late, I need clarification about what happened

[random] id=1e6d4c8f20a4ff9e58a72cde81eed6ed | 2 stars | Extreme delay in delivery. In fact, I have never had a purchase with such a long delay. I ask the baratheon for help to resolve this delivery.  
Thank you'),
    (60, 'Mixed issues with remote controls', 'Needs splitting', 'remote, control, controller, remote control, tv, smart, air, work', 42, 0.4, 0.6, 1.14, 85.7, '[nearest] id=b8d107d99003dbf53f99c8186fc2b4e6 | 1 stars | I bought a remote control and almost thirty days later I still haven''t received it.

[nearest] id=5f4f9f4fbe76b20a992d26c29bcfec2f | 1 stars | Good trade! 
I bought 2 products and the same one was not delivered correctly. Two controllers were purchased from this company and inside the box there was only 1. I need the urgent problem resolved.

[nearest] id=6ee93eca27c9c2bb09603ebe5f506b21 | 2 stars | I received everything within the right timeframe, but the control simply doesn''t work!

[nearest] id=dc0f63f5422e11cf1601c7fc8bc127ed | 1 stars | I RECEIVED THE PRODUCT WITH A BROKEN CONTROLLER, I ALREADY SENT AN EMAIL ASKING FOR AN EXCHANGE, BUT THEY DIDN''T REPLY.

[nearest] id=8b8ca94a15db8a34b9c4365202ec39cb | 2 stars | The remote control doesn''t work, so I recommend the store if it solves my problem or if the remote is just a scam.

[random] id=e3a2473b9feea73d670dfa1230a02582 | 1 stars | AQUARIUM CONTROL SHOULD TURN ON ALL AQUARIUM CONVERTERS, BUT I HAVE 2 TYPES HERE AND NONE WORKED. TO AVOID TROUBLE, I BOUGHT AN AQUARIUM DTV 8000 CONVERTER ON BARATHEON AND IT TURNED ON.

[random] id=e233e51d11511bf30e568c76360ace52 | 1 stars | I received only 1 Midea Split STYLE controller. 
Remote Control Missing for Consul Air Conditioner

[random] id=e114d71566c872683612e89bd8d5c235 | 1 stars | I bought a Consul air conditioning remote and received a TV remote

[random] id=054489c42e7a42ac12e216c7e5d63877 | 1 stars | I''ve been waiting a month and haven''t received the product, and I need it because my controller burned out, the product didn''t arrive nor did they give me any explanation...

[random] id=c6a0180d4e7ba4fe063c97e22f8ed72e | 2 stars | One of the products that was requested was not delivered! 
The request made was: glasses and the controller, they just handed over the controller! 
Awaiting your response'),
    (61, 'Order not received at time of review', 'Delivery', 'goods, received goods, receive goods, goods delivered, delivered goods, did receive, knives, went wrong', 41, 0.4, 0.6, 1.1, 90.2, '[nearest] id=1e6b8c42839b3a59d572bbfa86e89fa5 | 2 stars | To date, I have not received the goods.

[nearest] id=e631f5856db7948e06b7953e642be029 | 1 stars | I did not receive the goods...

[nearest] id=63fdf84481d7d818f505ebd0b73eed52 | 1 stars | I have not received the goods yet.

[nearest] id=fa82b9d7fc5317511ae9e931181e13ce | 1 stars | I did not receive the goods!!

[nearest] id=9743cfbdc4f2187079ffb7e12a7ff311 | 1 stars | I did not receive the goods.

[random] id=6638a90c1bce80a4a59e53ac750f3965 | 1 stars | I bought knives as a gift, I promised. My wife couldn''t deliver them.

[random] id=f0181f105ddf597a88dd00172bf43bae | 1 stars | One of my goods didn''t arrive and I''m counting on the site that it arrived but it didn''t arrive

[random] id=7bacbdbc339a96b8be7ddf0b1b7e6787 | 1 stars | Good evening, I did not receive the dish rack, I am still waiting

[random] id=03b8b7bde9dbb96d3d59cfdbc613acec | 1 stars | Goods arrived missing people, I contacted them and they did not return. Defective goods.

[random] id=c6a8ebde2122565bca89ff7d32b58c9e | 1 stars | It says the goods were delivered, but I haven''t received anything...'),
    (62, 'Wrong product received', 'Order fulfillment', 'wrong product, wrong, received wrong, wrong received, came wrong, product received, product product, product came', 40, 0.4, 0.5, 1.18, 82.5, '[nearest] id=e3b059877e3130f32aeb7de294aef7cd | 2 stars | I received the wrong product

[nearest] id=294196c6ff0f68261f1588d35f2b6d53 | 1 stars | I received the wrong product

[nearest] id=812a620f03fcf1ce62d49c186871be64 | 1 stars | I received the wrong product

[nearest] id=30339c21c1abe69dbf1cd497a3416a1a | 1 stars | I received the wrong product

[nearest] id=ad844b27d07c66f6443ab62db7c0d37c | 1 stars | I received the wrong product

[random] id=9ea2a500998974972cd036f674c22d72 | 2 stars | It looks like it already came used!!

[random] id=23a008b7ae9704e3b656a489d9da4681 | 1 stars | Product came wrong

[random] id=7260316eb89ac06328f2b1f2b765d117 | 1 stars | I was sent the wrong product!

[random] id=49b3a0f3ee5cab9c2a57b37c2e0c67b3 | 1 stars | Disorganization, product came out wrong.

[random] id=222cd4dbe0eb71662178d4c9640f8ca1 | 1 stars | I received the wrong product... someone else''s name... I don''t even know what to do'),
    (63, 'Mixed issues with rug orders', 'Needs splitting', 'rug, carpet, size, wrong measurements, 50, bedroom, traditional, clothes', 40, 0.4, 0.5, 1.2, 80, '[nearest] id=95cec42698f7c67a58ab4a284b55dca3 | 1 stars | Poor quality rug, or you can''t call it a rug if it''s a fabric sewn from plastic leather, I have already requested a return. No further details

[nearest] id=1e1c893ea281b407367ea57440e1bcb4 | 1 stars | My rug has not yet been delivered.

[nearest] id=a30bfc3a9fb4ea43dc2ad7c62e3336f4 | 1 stars | I''m very upset because I bought a rug and didn''t receive it, I''m trying to resolve the issue properly.

[nearest] id=1efffbf71e534f06957776cd3104b57b | 1 stars | I bought 2 rugs and only received one. I have already complained and received no response.

[nearest] id=801201064d076d29d3377c3a7bdf85dc | 2 stars | I bought 2 rugs and only received one

[random] id=667f3499d2c63fc4077fb3a191886b1a | 1 stars | Terrible store sent for the rug in China

[random] id=02a7a6889dce39e438acdbb139ab8f39 | 1 stars | Hi, only the rugs arrived, so far the mirrors are missing and the little frogs are taking too long

[random] id=eb83eca6c97a6e983b2ae962c4d898fe | 1 stars | I bought a basket of clothes and 4 rugs. However, no rugs were delivered, only the basket of clothes arrived.

[random] id=303d1805e472717da19793051a53ed91 | 1 stars | I did not receive the two missing products 
3-piece hand-painted kitchen rug kit - Raw
1 unit - R$ 35.00 each

[random] id=6eb22fdbb42ecce1a902bab10ce2520c | 1 stars | They gave me the wrong rug. I''m waiting for measures'),
    (64, 'Mixed issues with toner orders', 'Needs splitting', 'toner, printer, hp, tonner, black, yellow, printing, yield', 39, 0.4, 0.5, 1.28, 71.8, '[nearest] id=43d8e78966af9a8945cd778a29cd4ee3 | 1 stars | I bought two toners and only one came.

[nearest] id=18cb0179882672cfda1a52ddb6ceeb24 | 1 stars | I bought 3 toners but only received 2.

[nearest] id=670f77a2c95febd86430842c82a7e85e | 2 stars | I contacted the company that delivered the product and it was missing 1 toner. I tried to contact Lojas Lannister on the day the order arrived, but there is no channel to file a complaint.

[nearest] id=6bab66d8ee444e4d3bde0be717d9619e | 1 stars | Good morning, 

I bought 2 toners and received only 1 by mail. Because of this, we requested a statement regarding the delivery of the 2nd toner that we did not receive. 

Thank you in advance, 

Att.,

[nearest] id=9180e7ba0464a2a0d3edb0bee2f7c833 | 2 stars | I bought 2 toners and one was delivered at a time, but the invoice for the 1st product said 2 products were delivered, and I even filed a complaint about a product not delivered. Please ask for attention

[random] id=60a9e896bec8cc3ada143f2954262a25 | 2 stars | came black toner instead of yellow

[random] id=4e35d10e39e1a9c454fd220f9a79209d | 1 stars | Although the model is compatible with the printer, it does not accept the toner. I tested the toner I bought elsewhere, this one too, phaser 3040, and the printer read normally.

[random] id=386da4eff50e8bf8f70f562af7a28663 | 1 stars | PRODUCT WAS DELIVERED DEFECTIVE, WE MADE A COMPLAINT 5 MINUTES AFTER RECEIVING IT, COMPLAINED TO lannister.COM AND TO THE OPINION - LANNISTER WORD TONEER. 72 HOURS LATER, NO SOLUTION

[random] id=b92e70626c41a74b9a53b15bffbfd085 | 1 stars | The seller says the toner is compatible with my printer, but it isn''t; when you put the toner in the printer, you can''t close the cover. which makes its use impossible.

[random] id=0610cd28228b1f0f75bc2e7e755b66e7 | 1 stars | I bought two toners. 
They only sent me one (Q6003AB). 
Where is the other one?'),
    (65, 'Order not received at time of review', 'Delivery', 'são, rio, são paulo, paulo, live, brazil, sp, returned são', 38, 0.4, 0.5, 1.21, 78.9, '[nearest] id=4ef60fc337effaeca34f35c0ccd4aa1c | 1 stars | I didn''t receive it, it was overdue, I tried to locate it and said that: the product had left the São Paulo post office, sent to another branch, and at the other branch, I kept informing that the product hadn''t arrived there.

[nearest] id=e48e33afd383bf3af2c029949aff2b97 | 1 stars | I haven''t received the product yet... According to the website, it''s delivered. But delivered to whom??? I haven''t received it. 
According to the tracking, it appears STOPPED at the Rio de Janeiro post office. 
I await your response.

[nearest] id=43992f6d75ecc01ddd8c748b9362bc81 | 1 stars | my product did not arrive... according to the tracking it is stopped in Ribeirão Preto sp...

[nearest] id=d322c3ce8acfdb77982ca62d7e886a34 | 1 stars | My product was scheduled for delivery by 04/04, but to this day my product hasn''t even arrived in Rio de Janeiro!

[nearest] id=57b4919d803a60c34856ab05f5089971 | 1 stars | My order was not delivered
From São Paulo SP it went to Belém, PA, and never arrived here

[random] id=68ac9745acb009bf5ceba8ddc859acdf | 1 stars | I have not yet received the product, which has been parked in São Gonçalo since 03/29/2018.

[random] id=bae2f96456e8a35dc36bd4ef23fc5fa4 | 1 stars | I want to know when I will receive the purchased product? The last time I checked at the Post Office, it had been sent to the South region, even though I live in Salvador!

[random] id=4cc3444a8fea71ac32a1f60967ca6d43 | 1 stars | I don''t know where the product got lost, but it left Curitiba and didn''t arrive in Rio. No satisfaction

[random] id=6e41331438d5e516a5d19add4b90e191 | 1 stars | The product was not delivered, they said during tracking that it still hasn''t arrived at the Salvador unit, that was on 03/23/18 and today, 04/13/18, I have no further news.  
I hope you answer

[random] id=28b8ed17f809f2ab773b4a151a82b181 | 1 stars | The goods still haven''t arrived a huge amount, I made a purchase at Mercado Livre leaving São Paulo, the same place as this partner of yours, and my order has already arrived via PAC and yours hasn''t arrived.'),
    (66, 'Mixed issues in Baratheon orders', 'Needs splitting', 'baratheon, baratheon website, partners, ok, partner, buying baratheon, baratheon product, store contact', 38, 0.4, 0.5, 1.16, 84.2, '[nearest] id=3c513ec83f90fdf947962745e52e2acd | 1 stars | AS I SENT A PREVIOUS MESSAGE, I AM VERY DISSATISFIED WITH BARATHEON, I BOUGHT THE PRODUCT AS A GIFT ON THE SCHEDULED DATE, I WAS DELIVERED, WAITING FOR A RETURN

[nearest] id=c4412e419e214d1f2b59f879a066ddb1 | 1 stars | I haven''t received my product yet and I want it. 
I hope the baratheon takes urgent action, as it was the intermediary site for the trade.

[nearest] id=529b6c617623b1d7c6a580bf65013045 | 1 stars | I did not receive the product, and even after informing the baratheon what happened, they recommended I wait 2 days before the store would contact me, and that did not happen. I demand an immediate solution.

[nearest] id=717066632a093d79b59f4650fdb19242 | 1 stars | I did not receive the product correctly, another model was sent. I cannot contact baratheon and only contact the baratheon partner by email. I am waiting for a response.

[nearest] id=4a02cdb5ae44b765695161891f9aaada | 1 stars | If the store is not responsible for delivering the products, why do you stay on the baratheon website, since I have already called baratheon several times and said they would get in touch

[random] id=b1d218f3d372789a8db1ea0a425abe7e | 1 stars | COPRA CAME WRONG AND I CAN''T COMPLAIN TO BARATHEON BECAUSE THE PHONE IS ALWAYS BUSY.

[random] id=ade115f87d940014d7e65c54e532fd2b | 1 stars | I have already sent an email without a response to baratheon. I received only one of the products from the purchase and what I received came out different from the image of the product sold on the site and it also came defective (stains). I''m waiting.

[random] id=a46e676d0e411e25d4f379289cd3094a | 1 stars | I have always been a natural Baratheon buyer, in this last purchase it left much to be desired, merchandise that was supposed to be a wedding gift, it hasn''t arrived yet, I am amazed and very annoyed. Since 06/12.

[random] id=59adf3e2a96e11befb144771d7794833 | 1 stars | I won''t buy anything else from the baratheon

[random] id=fb83f879a7eff7a6bdc9c9860bc72615 | 1 stars | I do not recommend this store, since I had never had any problems buying through Baratheon, I made sure to research the supplier, after the delivery time passed I went to research and there are several complaints'),
    (67, 'Order not received at time of review', 'Delivery', 'arrived product, product arrived, arrived, product hasn, far product, hasn arrived, arrived day, hasn', 37, 0.3, 0.5, 1.16, 83.8, '[nearest] id=5e797a7e563d5650a753de8c55ad3898 | 1 stars | The product has not arrived yet

[nearest] id=d838d6e37f4ee0ce4d0a56e5d5211038 | 1 stars | The product has not arrived yet

[nearest] id=5f112dd1b7d7337a977b2d7def61922c | 1 stars | the product has not arrived yet

[nearest] id=8ec93794b94de252c0d835882c41f7bb | 1 stars | The product has not arrived yet

[nearest] id=ee9b99e11ec627e17202dd2d98ce28f7 | 2 stars | The product has not arrived yet

[random] id=d9382b4eab8c3f721bf6579ef9f3b406 | 1 stars | Product has not arrived yet

[random] id=d2a09ac205127f576265837b686126c4 | 2 stars | The product has not arrived yet.

[random] id=1a9c18a18b0c077b1efd193d13736da5 | 1 stars | My product hasn''t arrived!!!!!!!

[random] id=a8606f402e56be47a43eac2d5384cba1 | 1 stars | The product has not yet arrived on site

[random] id=094b5d5ffff5d37b6195b4674ac84362 | 1 stars | THE PRODUCT HAS NOT ARRIVED TO THIS DAY.'),
    (68, 'Mixed issues with scissors and grooming kits', 'Needs splitting', 'scissors, razor, wire, scissors kit, cutting, blade, defect, kit', 36, 0.3, 0.5, 1.19, 80.6, '[nearest] id=a2d62a57e2b5e70a60997378ae059c07 | 1 stars | Please reply the shredding scissors came with a defect, need to be replaced

[nearest] id=a2d62a57e2b5e70a60997378ae059c07 | 1 stars | Please reply the shredding scissors came with a defect, need to be replaced

[nearest] id=989b3bb8eda22c1a26ff318e0ed0e853 | 1 stars | I bought a few razor wire scissors, but I did not receive the model chosen by the site

[nearest] id=da72ed715a7d4a22ea6ca24ab736f0be | 1 stars | Terrible merchandise, one of the scissors came limp and blind. 
I will not return it because I know it will be a lengthy process. 
However, I will be very dissatisfied!

[nearest] id=606dad75a0a047aa73ecc358e3f59642 | 1 stars | I didn''t receive any product! After things are sorted out and my scissors arrive, I can give a good review!

[random] id=a942a903bcd2a02915a0d3ad6055dfc3 | 1 stars | I thought an original product would arrive, not a fake. It arrived before the deadline, but only the scissors arrived, the machine didn''t even arrive with it. If the scissors are horrible, I''m imagining the machine.  
I don''t want any more.

[random] id=6b1b4ee77c1d54aefd56555bec98aa0b | 1 stars | Terrible product, one of the scissors came with wedges, I won''t send it back because I know it''s a lengthy process, but I am unsatisfied with the product.

[random] id=88c2ca4a145483d52752ab4aede53585 | 2 stars | I am unemployed because my scissors kit with razor wire doesn''t arrive and I want to receive it, I have been a customer for so long and this is happening to me, how will my quote be

[random] id=12f4400029f175e7e2ebfa35b106b899 | 1 stars | The deadline was met, however, the product quality was terrible. The product does not come in Philips original packaging and shows differences from the original blade. Use has been demonstrated by

[random] id=2f99a97553706c6c156f91e844a6f37d | 1 stars | Poor quality kit, scissors grow and pull the hair; I didn''t like it. 
I requested a cancellation but they still haven''t sent me any email'),
    (69, 'Mixed feedback on delivery speed and product quality', 'Needs splitting', 'fast, slow, speed, fast delivery, delivery fast, fast product, delivery, faster', 36, 0.3, 0.5, 1.44, 55.6, '[nearest] id=28e20f3ef22e8795ea14e65f54e087a3 | 1 stars | Very slow delivery. I have not yet received the product

[nearest] id=90b582924c8a22472d5bbff1a9bf327f | 1 stars | Fast delivery but the product is horrible.

[nearest] id=ab125211266c7cb8542597fc230766a3 | 2 stars | Delivery was fast, but the product was of terrible quality, thin, it didn''t come close to what I expected, it''s true it was cheap but I wouldn''t even pay 10.00.

[nearest] id=eb192f11c35521a291202bc1ada26623 | 1 stars | Super fast delivery... Product with great quality... Highly recommend...

[nearest] id=d769d6d2f03d36b3a7598cd23cf57ef8 | 2 stars | Very slow delivery, took more than 15 days to deliver, and even so, they only delivered one of the products I made.

[random] id=ccad6a5f22e0e7035d92ce7e4537e7be | 1 stars | This partner is very slow, if I hadn''t complained every day, the product hadn''t arrived in time for Children''s Day

[random] id=b521c473ecaeb59e163fe391603c7cec | 1 stars | I thought since it''s a reputable store delivery would be faster, I found there was a lot of bureaucracy and too much time

[random] id=d1ec99dfaf77d5a5771faa5eec763ebe | 1 stars | Delivery was fast but the product is of very poor quality. 
It has already torn on the first punch

[random] id=4c1563dc28a5340594c4a9055e53fe4f | 2 stars | Delivery was fast, but the product was poorly packaged and the jar arrived burst. I had to use half of the jar (which I managed to save) by placing it in the pot.

[random] id=8c3a4d5390b2ccf084b413054dbaa3a0 | 2 stars | I would recommend it, if you weren''t in a hurry to receive the product in terms of delivery, you''re losing badly to the competition. A store of this size is so busy making a delivery and needs to speed up this part.'),
    (70, 'Mixed concerns about perfume authenticity and quality', 'Needs splitting', 'perfume, fragrance, counterfeit, smell, box, using, sealed, fixation', 36, 0.3, 0.5, 1.28, 72.2, '[nearest] id=3857c6b455a4d1f5b4253fbf4bcb2e4e | 1 stars | I always buy this perfume at this store, but this time it is counterfeit and I have already requested an exchange, waiting for a response.

[nearest] id=27e23e9a4217bbbf2e98610d19b2ea59 | 2 stars | The purchased product does not have the same quality as other perfumes from the same brand I bought earlier.

[nearest] id=8e47d81d9a2259f0ff7664c7b715f9da | 2 stars | THE PRODUCT ARRIVED ON TIME, BUT IT DOESN''T LOOK ORIGINAL, IT DIDN''T EVEN COME IN THE ORIGINAL PERFUME BOX. 
IF THE PRODUCT IS NOT ORIGINAL, I THINK YOU SHOULD BE WARNED

[nearest] id=7f88572b1b1cd27bedc3ee707cb69712 | 1 stars | Very weak fragrance, product appears to be counterfeit.

[nearest] id=07f1ee6108ca1aa94fd4379ead6d96e3 | 1 stars | The product was received in sealed packaging; after opening, I noticed the perfume had the spray cap with an aged collar with scratches and the metal part loose. I suspect the originality.

[random] id=b640cec96b05cf1a01c5a197507869f7 | 2 stars | The perfume I received has different packaging from the photo on the website and also different from a perfume just like the one I have at home. The smell is quite similar, but not the same. Anyway, it looks fake.

[random] id=748a7105739819685ec4fa87be4da715 | 2 stars | I received the perfume, but it came without the Adipec seal, I didn''t like that. Besides, it was poorly packaged, the cellophane in the box was poorly sealed, I bought it from one store and received it under another''s name, I didn''t understand??!!

[random] id=4ff0267225dd964f30b164e8500bb7bd | 1 stars | I''ve had this same perfume before, and it doesn''t hold great, but the one I bought with you doesn''t hold well, and I''m completely dissatisfied.

[random] id=398b7a4f507c1b4b4ee29ed3332d0ad9 | 1 stars | Packaging different from the view... questionable fragrance

[random] id=f69452c80acfeaf36b3fbca2261e9d86 | 1 stars | The smell of the product is very strong! But for the price, I have nothing to complain about!'),
    (71, 'Product return requested', 'Cancellations & returns', 'return, return product, want return, want, formula, bought want, return want, product want', 36, 0.3, 0.5, 1.14, 86.1, '[nearest] id=3abaf6217e7c80e962446cc98ab6b74a | 1 stars | I want to return the product, I have already requested a return

[nearest] id=86428e1c716345964325a3f595c260b0 | 1 stars | I want to return the product

[nearest] id=9a398a569312f6e58b054b0136c91260 | 1 stars | I want to return the product

[nearest] id=98bfdf333b8b7aeed8ba57d4c992f110 | 1 stars | I am requesting the return of the product.

[nearest] id=4548534449b1f572e357211b90724f1b | 1 stars | I want to return the product, I bought one and another;;; 
I want my money back.

[random] id=d55995af4ae6ce8652634df2334f13e6 | 2 stars | The delivered product arrived different from the product shown in the site photo, which could lead to a mistake during the purchase. I am trying to return it on the website, but the process does not complete when I try to continue.

[random] id=c7c623cd643523c4f570e2358dec9e61 | 1 stars | I bought two products from the same store but was receiving, I haven''t received any return from the store so far.

[random] id=020d714aa7bbcd17ce3777ede56809d7 | 1 stars | I bought the product but it was not delivered; every time I contact, they guarantee a 48-hour return within 1 day, but they never return the delivery, as it is already 14 days late.

[random] id=d253ce8ab17e2c98d9c395a0c8c046cb | 1 stars | If part of the product is missing, a return has already been requested.

[random] id=cfe95ece21e5fa6f7fd74c4f14adb404 | 1 stars | I WANT to make the return.  
What procedure, please?'),
    (72, 'Mixed issues with mat and mosquito net orders', 'Needs splitting', 'mat, mosquito, mats, mosquito net, net, bought mat, pvc, rubber', 34, 0.3, 0.5, 1.29, 70.6, '[nearest] id=d0cf723144715e66cea360b7f257f534 | 1 stars | I only received one mat and bought 2

[nearest] id=20b66aa9894da6141d032bf4bf0f7882 | 1 stars | I bought the mat and after 2 days the store called me saying they didn''t have the product in stock... It was refunded but I didn''t get anything extra....

[nearest] id=8f91e08cfb03051ac4e3f1b512eafc34 | 1 stars | I bought 2 items through this order, but only the support was delivered. The mat has not arrived so far, and it states here that both items have been delivered! Please send me the mat urgently!

[nearest] id=34a894fae7e2738f78af1a5aad298824 | 1 stars | I bought 6 mats and only received 4. Two are missing.

[nearest] id=0ffae99e57188428340c206afb957a1c | 1 stars | Marks as delivered 2 products.... but in reality I only received 1.... Butterfly mat missing

[random] id=8937ffc793129f6dc2fe84b03645bfda | 2 stars | I bought the mat as a gift and unfortunately it came smaller than advertised

[random] id=e44d35fe83dec0194ff929af5c9f1bac | 1 stars | I ordered 2 Elegance single mosquito nets and 1 queen. 3 single mosquito nets arrived and no queen mosquito nets. The 3 invoices that came describe other products, not the ones ordered.

[random] id=6b667c97d9dbb57b0d3dd327934177c1 | 2 stars | The mosquito net is different from the one I bought. The illustration shows the piece with a larger diameter rim and a well-gathered fabric. What I received is like a funnel. I hated it.

[random] id=f5bd18ef1666cff2762104f5bed51b83 | 1 stars | One of the products did not arrive. I only received the mosquito net and it does not hold it at all. I thought the two orders were together. I am still waiting. The mosquito net arrived in perfect condition.

[random] id=1edf2a3596b417ee8485f64c7c2109ac | 1 stars | I bought rubber mats for TR4 Mitsubishi from the store delivered a horrible PVC mat
in the title of the TR4 rubber mat, 
they deceived me, now what can I do since there is a return fee, because'),
    (73, 'Order still missing after weeks of waiting', 'Delivery', 'hasn, hasn arrived, month, product hasn, month ago, ago, month placed, arrived month', 34, 0.3, 0.5, 1.21, 79.4, '[nearest] id=724539bf8668b7cf318df67996dc8718 | 1 stars | It''s been almost a month since I placed the order and the product still hasn''t arrived.

[nearest] id=724539bf8668b7cf318df67996dc8718 | 1 stars | It''s been almost a month since I placed the order and the product still hasn''t arrived.

[nearest] id=26c4f5c4afe6aa8f0573f4c0b5b4610c | 1 stars | It''s been over a month since I made the purchase and the product still hasn''t arrived

[nearest] id=4c36d261a36a98c4b322f635c4c370d1 | 1 stars | It''s been a month since I bought the product and it hasn''t been delivered. Even after a week after the delivery deadline.

[nearest] id=17a87c6d2690a9123a94531ea4f16bbc | 1 stars | It''s been more than 15 days since I made a purchase and nothing from the product has arrived. But they received it, which is good! Now I have to chase after the company, it''s really the end, you see...

[random] id=4b0e42e2da86364979fed4fe4534fe78 | 1 stars | My product still hasn''t been delivered, I bought it a month ago and still nothing.

[random] id=924d34831f9d5101cdf11606a63271c8 | 1 stars | I bought this crap almost a month ago and it hasn''t arrived

[random] id=a1c89ee75aad49c3e5633106fe8b8e82 | 1 stars | Good evening, my purchase was made more than 3 months ago and still nothing. Summer ended and my daughter ordered the unicorn float every day. I did not receive the product.

[random] id=9eb9fc22feb0a16258d04956fd740847 | 1 stars | I made the purchase over a month ago and so far it hasn''t arrived.

[random] id=2b44ce582165d32190bea2bbdf650977 | 1 stars | It''s been over a month since I placed the order and still haven''t received it!'),
    (74, 'Conflicting reports on meeting delivery deadlines', 'Needs splitting', 'deadline, deadline deadline, day deadline, deadline met, met, 23 far, gave deadline, deadline given', 34, 0.3, 0.5, 1.24, 76.5, '[nearest] id=b0d321652e7fdb2e3c568d8206731439 | 2 stars | Did not meet the deadline

[nearest] id=ffa4ca3775c8867f65d5e64409800fed | 1 stars | The deadline has not yet passed.

[nearest] id=534935b9395a0751ecfece59dafe804a | 2 stars | The deadline was not met

[nearest] id=223e233bcc19e29c3a1057f5b4d34435 | 1 stars | Missed the deadline

[nearest] id=58484fff833bdf932620ef496492dd33 | 1 stars | did not meet the deadline set

[random] id=527350c6701a599046a2e687a76b7a61 | 1 stars | After 10 days from the deadline for submission, on 04/17/18, there was no contact to justify the absence.

[random] id=319cb3c58d82d2e2b9ae220b9e8ee82c | 2 stars | Good afternoon, it was before the deadline

[random] id=1948b6e258774c3447aa22b55460c9f7 | 1 stars | The deadline has already expired

[random] id=88fac74af5c31634c89d748601b761db | 1 stars | I arriveArrived before the deadline

[random] id=036b244eabac2a6d9b42463768d989bf | 1 stars | Promised deadline but not met.'),
    (75, 'Order not received at time of review', 'Delivery', 'product haven, haven received, received product, haven, assess haven, received, assess, time haven', 32, 0.3, 0.4, 1.16, 84.4, '[nearest] id=146dce4479e8137b0c1287d4963b1340 | 1 stars | I haven''t received the product yet.

[nearest] id=1f3f5e3000ed6307fbda490057bfa59b | 2 stars | I haven''t received the product yet.

[nearest] id=4cc9dc519327a019f0193e75e34c851d | 1 stars | I haven''t received the product yet.

[nearest] id=09405b70c02b15c1260a000fe1df5fe9 | 1 stars | I haven''t received the product yet.

[nearest] id=c25c7fc4b8c869de1ccf33e60044bec6 | 1 stars | I haven''t received the product yet.

[random] id=606b6258c1c9d5c091b2857bae6e526a | 2 stars | I haven''t received the product yet and it''s already listed as an interlocutory

[random] id=deff1f0853e25b9cc02476848131b52e | 1 stars | I haven''t recovered yet

[random] id=e46a9d269af262f79800f1ccdef9cb81 | 1 stars | I haven''t received the product until today

[random] id=6f8f95f14128b25cc60c07d46f0946e6 | 1 stars | I haven''t received the product yet.

[random] id=d83b093a4f5e2f0a533fb3ea170e89dc | 1 stars | I haven''t received the product yet.'),
    (76, 'Mixed issues with cookware orders', 'Needs splitting', 'lid, pan, pot, grill, arrived broken, broken, pan came, cooking', 32, 0.3, 0.4, 1.34, 65.6, '[nearest] id=5b189c0080f0d4dc34684437506239d6 | 1 stars | The cook top lid arrived all broken. I asked for a return.

[nearest] id=e9a415465463fb3ab6e0fe7eb151c7ae | 2 stars | I bought 2 pots, only one came.

[nearest] id=1458dac0e909a9ecddb2a2e07f65c9d1 | 2 stars | I bought two pots, but only received one pot!

[nearest] id=86b2d291de4ad5e739da3f61c91d45da | 1 stars | All the products arrived broken and absurd, they were very poorly packaged and there was no specification on the box saying it was a fragile product. The 3 clay pots I bought arrived broken

[nearest] id=6b1e30af35e98780170a8d04784ed8dc | 1 stars | I bought two pots, one 20 cm that arrived and another 16 cm one that I haven''t received yet. I''m waiting for a response.

[random] id=355348c5516887922bf4035cd9032d08 | 1 stars | I didn''t receive the pot

[random] id=8053073c46ce742bbc37d9df990a0bd0 | 1 stars | Even with the delivery smashed, I still want my pots

[random] id=86b8f28757b213a5f9888c8f31f15dc5 | 2 stars | It seems to hold the food well without wilting (shoestring potatoes) but the lid is strange, it seems it won''t close. And the stainless steel lid is ugly.

[random] id=ecd4ffbba8ca91acae946a125706c279 | 2 stars | I received that black-coated frying pan, which is worth less. I immediately requested an exchange, but the correct product was not available. They sent anything to the place without consulting me

[random] id=fc9217eca28081c3f4d88d82f2b01e37 | 1 stars | Small pots, I didn''t notice the dimensions when I bought it.'),
    (77, 'Mixed issues with toy orders', 'Needs splitting', 'doll, daughter, toy, series, inmetro, bros, inmetro seal, single box', 32, 0.3, 0.4, 1.22, 78.1, '[nearest] id=e00270a3fb86b64eebf1e79f59e93a8a | 1 stars | I did not receive the products correctly, one doll was missing because I bought two

[nearest] id=a87c19be40ccbb6551217e26332a1bbc | 1 stars | I was extremely disappointed. I bought 2 dolls through the website and two weeks later the purchase was canceled due to lack of product. I missed the opportunity to buy at another store and the product sold out.

[nearest] id=560effdc2aaba0ed5d37ed8a98cc6af2 | 1 stars | I received another doll, I want to return it and I can''t get in touch! I would never buy from this store again!

[nearest] id=244635eb26a07088f6df3f091912a33f | 1 stars | I bought 2 dolls and received only 1.

[nearest] id=840257883f9664e315f38949ac0b17aa | 1 stars | I bought two dolls lol and only one came

[random] id=2e7d87a1ee58927a51926e796e476ace | 1 stars | Hello, good afternoon
n came the doll series 2 and yes the series 3

[random] id=8d1f14ee3841f8e908b7a52476d4cfcc | 1 stars | They sent another product instead of the one I bought. I bought a Bumbleebe, they sent a Batgirl, which we already have, my daughter was eagerly waiting for this doll because we had been after it for a long time.

[random] id=3163f181a888c2a1ab13a5c69334358d | 2 stars | It arrived, but only the bed. I''m waiting for the collar and the drinker. So far, they haven''t even told me it would be sent later. Not even a contact from the salespeople.

[random] id=f8ac2ca757c6702a8f7b9f82a3361b54 | 1 stars | The doll is not the same as the image on the site, so I was quite disappointed, because whenever I bought some things through this site, they were well served

[random] id=ee6d0a3b46517c973b849cf1a8b7c220 | 1 stars | I received this request on time. The Mermaid''s request was supposed to arrive by the 7th and nothing by today the 9th. I''ve already sent two emails and they haven''t replied. Very neglectful. My daughter is asking for the doll.'),
    (78, 'Product arrived defective', 'Product quality', 'defective product, defective, product defective, came defective, defect, defect product, product came, came defect', 32, 0.3, 0.4, 1.25, 75, '[nearest] id=95cfb15ad3477fec574b561d1daea972 | 1 stars | Product came defective

[nearest] id=6ebb919c9387777d2073e7c50eebd352 | 1 stars | Product came defective

[nearest] id=95cfb15ad3477fec574b561d1daea972 | 1 stars | Product came defective

[nearest] id=ea0036b547cb7e145507d50c4d64ce2a | 1 stars | product came defective

[nearest] id=2015db117969611f3b471e50385a90e2 | 1 stars | Defective product

[random] id=b6d959c77439cee3748285df1e17ec26 | 2 stars | Came with defects

[random] id=50a97079bab9b08502ac7ad2d962ae78 | 2 stars | Product defective...

[random] id=3001689d9a6ef685282eefadcf01cf5b | 2 stars | This product came with a defect

[random] id=11b54d6b032c22b3219b4c3030795d95 | 1 stars | Defective product.

[random] id=052c5a33299681185642259725a73992 | 1 stars | There''s only one problem. She''s marking it wrong'),
    (79, 'Mixed issues with supplement orders', 'Needs splitting', 'whey, chocolate, shaker, universal, rage, bought universal, taste, ordered', 31, 0.3, 0.4, 1.26, 74.2, '[nearest] id=a12b8d53aefce2a1c10541c611fd6c97 | 1 stars | I received part of the order. Only the whey. The creatine didn''t arrive. I sent an email asking about what happened and got a response!

[nearest] id=216e9e72c78bd565c099e40fc426b757 | 1 stars | I bought two products and only Whey Protein arrived. I checked the Electronic Invoice and only Albumax didn''t arrive. I don''t understand this supplier''s delivery. I''ve already complained!!

[nearest] id=1dcdc28aa4c1817a9bd6976e40c66420 | 1 stars | Not even the creatine arrived at one of the wheys I ordered

[nearest] id=430a1e8f51ceca3105e85821f78bde79 | 1 stars | The product arrived without any problems. But that''s not what is being said. Its nutritional table is misleading and the product is adulterated! It''s not isolated whey protein!

[nearest] id=ceb0ed8e3dbbea01d9b79a531140f9f0 | 1 stars | I bought a whey protein and creatine and only the whey was delivered; it''s been a week since the whey was delivered and no satisfaction from the store was given, and they didn''t even respond to the message I sent.

[random] id=0beceb2875da14511aec4973b6db6573 | 1 stars | It wasn''t the flavor I ordered 
I ordered CHOCOLATE flavor
And came vanilla flavor
I was very upset, I didn''t check the flavor before opening it, I thought I could trust you.

[random] id=b9447a47907cadc3932ef98f7e977c6a | 1 stars | I bought 3 Whey Protein and 1 Hemo Rage in the same order, and the Hemo Rage didn''t arrive! However, so far I haven''t received any information from the seller, it just appeared to me as if everything had been delivered!

[random] id=e8ef92df93348dc8d96b1b6a8b0567ee | 1 stars | supplier did not send the correct product. I requested the chocolate flavor and was sent another flavor.

[random] id=42fb7adaf55df6fa1f17e848b6617605 | 2 stars | The product''s taste is bad and gave me gas after taking the recommended amount. I''ve been using Whey since last year, and this was the first time a product made me feel unwell.

[random] id=55ffbc6435b1f6ce484421370d364401 | 2 stars | I placed a single order, and it came separately. Deliveries missing a product (best whey)'),
    (80, 'Card charged for canceled or undelivered order', 'Refunds & billing', 'card, credit card, credit, refund, canceled, stock, refunded card, charged credit', 30, 0.3, 0.4, 1.03, 96.7, '[nearest] id=c81d32b3122976c9b59dc2d0fec488b7 | 1 stars | I need to receive my product.  

or cancel a purchase made on the card.  

I await urgent response or refund.

[nearest] id=7ee0b28d45ccec1de14578bece79af0d | 1 stars | I request a refund of the credit card payment due to non-delivery of the product.

[nearest] id=cdf7e0ccf26ce958423a8163447190db | 1 stars | TERRIBLE SELLER, CANCELED MY ORDER WITHOUT NOTICE AND LEFT ME A BIG PROBLEM WITH THE CARD ADMINISTRATOR BECAUSE THEY DIDN''T CANCEL THE SALE. NOW I HAVE TO PAY WITHOUT HAVING THE PRODUCT.

[nearest] id=ca6a4886877c4bcec847859c0e3596cb | 1 stars | I canceled the product and still haven''t received a response regarding the refund on my card; on the contrary, the charge came for it!

[nearest] id=d4ff0377b49ce1f5606f66aac0fcf10b | 1 stars | I am completely dissatisfied, I bought two products and they were not delivered, they are charging my card, and they didn''t even give me a solution, giving the product canceled, but not canceled by me,

[random] id=4d7293ad5e15209e5caccd76f22b1422 | 1 stars | I need a position on the product or I want my money refunded because the card payment has already been made.

[random] id=dcc5e2607f09308424f75ffdb5212bc8 | 1 stars | The outsourced provider said they had no product in stock, so the purchase was canceled and I still haven''t received the refund on my credit card!

[random] id=049c8284b929c7fa788a9304e3f7a7cd | 1 stars | I ordered and paid for two products, received an email I can''t refund my card6

[random] id=8f7ccbf41892b4e44aa40361a5cb4350 | 1 stars | I bought it on a credit card and that''s it! The product didn''t arrive and the purchase was billed to my card! Now I''m waiting for a refund! So I don''t have to take other measures! Because where are the rights of c

[random] id=6ea9c8549545c1131ebe64fd85ba23f6 | 1 stars | I bought the product by card. The sale was made and days later the store canceled the product and I refunded the payment'),
    (81, 'Order not received at time of review', 'Delivery', 'receive product, did receive, product did, receive, did, website listed, good didn, product website', 30, 0.3, 0.4, 1.07, 93.3, '[nearest] id=d530c25a788029e15bb6ad902446e38b | 1 stars | I did not receive the product.

[nearest] id=86e6299fc8bd075add009981156faca4 | 1 stars | I did not receive the product.

[nearest] id=2b76a807f1a34d80148fa3c5bc4ca71c | 1 stars | I did not receive the product.

[nearest] id=541609a3871335766212c852e9c8e6db | 1 stars | I did not receive the product.

[nearest] id=84cabc30f97a349b59e80c6f4a782977 | 1 stars | I did not receive the product.

[random] id=38d8018750b66db86d1ffff4c78ae209 | 1 stars | The website has delivery information and I did not receive the product.

[random] id=85c3fab7771ced653dbe847f5aeff215 | 1 stars | The site is good but I didn''t receive all the products.

[random] id=103d39074fa26b7bfd65101962bbec58 | 2 stars | I did not receive the product.

[random] id=e8df98e7a441995719786f76ac3daf11 | 1 stars | I did not receive the other product

[random] id=f2df57ee9dcec7b9856dc25ed8882a80 | 1 stars | I did not receive the product at home. There are people at home all the time to receive it. Please provide the name of the person who received it... I have already asked everyone here and no one received the product.'),
    (82, 'Order not received at time of review', 'Delivery', 'did receive, receive product, product did, receive, receive products, did, simply did, products did', 30, 0.3, 0.4, 1.07, 93.3, '[nearest] id=3f6dc3d7a268249b780625351bac1edf | 1 stars | I did not receive my product

[nearest] id=11f7387d7b3e5918afaa51399f107f59 | 1 stars | I did not receive my product

[nearest] id=ceedebddd1fe3d8c887cf56ec8c02864 | 1 stars | I did not receive my product

[nearest] id=e5b48a584cec8406e2722967491b4627 | 1 stars | I did not receive my product

[nearest] id=b8d3f87f4ce2854b41205fcc9363e3d0 | 1 stars | I did not receive my product

[random] id=7c92e0cf5216a579027044df83dccb6f | 1 stars | I did not receive my products

[random] id=daa9eccb5a9b4d596e62ebbe81d9d6f1 | 1 stars | I DID NOT RECEIVE MY PURCHASE

[random] id=791794735a2f3b5784056eae747e86a5 | 1 stars | I did not receive my product

[random] id=344cf24ff911c91418366b6d88746cf7 | 1 stars | I did not receive my collagen product

[random] id=091d0a45cde9d3d50a654c09e8fc3bbb | 1 stars | I did not receive my product.'),
    (83, 'Order still missing after weeks of waiting', 'Delivery', 'ago haven, haven received, ago, haven, received product, month, month haven, days ago', 29, 0.3, 0.4, 1.07, 93.1, '[nearest] id=c85222ec2ed67542ddf2b33bd848cea6 | 1 stars | I bought it almost a month ago and still haven''t received the product.

[nearest] id=c0c9db6ac7aa9c9cd9b86bd1c16e2899 | 1 stars | I bought it over a month ago and haven''t received the product.

[nearest] id=aabca8f2a1517ea2de2a1babbd924aea | 1 stars | I bought the product a long time ago and still haven''t received it. Very time-consuming.

[nearest] id=a8b3acafef77de433d34215c9e24964c | 1 stars | I bought the product and still haven''t received it to this day

[nearest] id=e7cdcdf6d22689f2da5d4251d3f84a52 | 1 stars | It''s been more than 30 days since the product was purchased and I still haven''t received it.

[random] id=8d5c94767f299be3d6f88fd407377fa8 | 1 stars | The purchase was made over a month ago and I still haven''t received the product, even though the need for it for the project has already passed

[random] id=e573b6fc2883af0bc91b8d9eb2edb47a | 1 stars | I bought and paid for the product more than 20 days ago and still haven''t received it.

[random] id=161a3cf63abdd8f97cdd9255b1de7820 | 2 stars | It''s been almost a month and I haven''t received the product

[random] id=e71b2c040bdd87f9765aa83c4c3a6b02 | 1 stars | It''s been a month and I still haven''t received the product.

[random] id=199a383dc661c235635c3ed7b26f0f0f | 1 stars | I haven''t received the product, more than 1 month of waiting.'),
    (84, 'Wrong model received', 'Order fulfillment', 'model, bought model, model sent, machine, model came, model received, match model, sent model', 29, 0.3, 0.4, 1.21, 79.3, '[nearest] id=a7c069e626dbe0599ed351af7266e9fb | 2 stars | I bought one model and another one came. I hope they exchange it for the correct product!

[nearest] id=7e3428c8014fc4a420ec67a216b78c69 | 1 stars | I received a product of a different model that I bought.

[nearest] id=e42fae5637cb7fdadbf376e39f237a5c | 1 stars | I received the wrong product, bought one model, and another one came

[nearest] id=df7cf7e5408bb6b56863a21966ff2547 | 1 stars | I bought one model and they sent another one.

[nearest] id=c7b9b643679615786e672e08c4485263 | 2 stars | I placed an order and another model came. 
It leaves a bit to be desired, consumer interest, I had to contact the website, I can''t

[random] id=3220c1b08c9260ef41390289753544e2 | 1 stars | The purchased product was Mbp-662, the supplied was MPB33S

[random] id=6c15fc00ab4ac19a3aa355dad9112394 | 1 stars | In the photo, the model is sh013, I received a sh012

[random] id=216f51c018d208ed006dd6d73367552b | 1 stars | I would like to request the product exchange because they sent the model away.

[random] id=b5c523f3b12ccb1e15aa3c8224014f3b | 1 stars | The delivered model was not compatible with the Cruize LT

[random] id=264141bb4d5f1ccf61dd47b7fb436dfb | 1 stars | The product does not match the model'),
    (85, 'Customer complaint remains unresolved', 'Customer support', 'solution, problem, resolve, resolved, problem resolved, try solve, contacted solution, solve', 28, 0.3, 0.4, 1.07, 92.9, '[nearest] id=6df44a385888f80408015d7e82267506 | 1 stars | I am asking for help to resolve this problem. I have not received the product so far, after 2 months from the order. I await a response

[nearest] id=54048bb2c5e06bc2ab4e6da878bcf6cd | 1 stars | I haven''t received the product and the store doesn''t even want to give me a solution.

[nearest] id=30604a566fac92a86ec4cb8f9545e993 | 1 stars | I still haven''t received the product. I bought the product 30 days ago, and I am very dissatisfied. So far my problem hasn''t been resolved

[nearest] id=df4e1e05fa40b3fff7574e386f904afd | 1 stars | So far, I have not received the product and have not contacted me to give me a solution or request a refund.

[nearest] id=30d18971ffe31bae2f78cc585631d90c | 1 stars | Product hasn''t arrived yet, I tried to contact you to find out how to solve the problem

[random] id=9dd82c651799bbaeabfd11deed989cd4 | 1 stars | Sent the wrong product and to this day has not contacted us to try to solve the problem, Terrible store.

[random] id=b4da3b9037daf7ea39dd8c4a8f675ef0 | 1 stars | Very dissatisfied because I bought the product, did not receive it, and have no position on how I should proceed to get the product or get my money back. Honestly, I would like a solution

[random] id=33f97cf61284feabb0664d7c2486b193 | 1 stars | I sent a message to try to solve the problem and so far I have had no response

[random] id=5e6181cf56646f7df53b4c25555c2eb2 | 1 stars | They contacted me, but there was no solution. It was posted but never arrived and they didn''t send another...

[random] id=3bd61c844b4564741f533db85cbeddce | 1 stars | The product was not delivered, it was sent by mail and they did not receive it on site. I can''t contact the store to resolve it'),
    (86, 'Mixed issues with audio equipment', 'Needs splitting', 'headphones, mp3, player, sound, headphone, bought headphones, radio, don work', 27, 0.3, 0.4, 1.22, 77.8, '[nearest] id=d3ab3abdad3c74e96299296cfd59b003 | 2 stars | I am satisfied with the purchase process but not with the product. The headphones are of poor quality and the product has a very poor instruction manual.

[nearest] id=acba329d6d2230e22c62f190f98c49e7 | 1 stars | I bought two headphones of this model, but only one arrived and the one that arrived is defective. I want to return it and declare myself completely dissatisfied.

[nearest] id=8b085defb14ff6825dbba5594bf4bd7d | 1 stars | The product is not worth the price charged. The headphone material is low quality except for the sound, which is very good.

[nearest] id=06408729c86f3acfa45f4545c96ce67c | 2 stars | I received the MP3 without the headphones.

[nearest] id=95522899f02be1acb00c4d43823b9e5e | 1 stars | I received a different product than the one I bought, it doesn''t fit on the phone, it''s smaller and it''s not compatible with the audio outputs, side buttons, the headphone comes out, everything is different.

[random] id=26c6ce54aa7efa2f06af2c8976bf86a7 | 1 stars | The Sony portable radio product has not yet been delivered

[random] id=f4d2c6ed9bebda9d41573e30f3d629b5 | 1 stars | The MP3 player doesn''t work, even after changing the battery several times. I had to return it.

[random] id=f9892402c5e911cc38c9224d0e1292ce | 1 stars | You buy an mp3 player to listen to your music in mp3, right? Wrong. The product came scratched, doesn''t load mp3, I tested several cables, several pcs, and nothing. They charged 40 reais for something bad and broken.

[random] id=6d504d2e91acbe41dcb9b57ad7834c00 | 1 stars | The headphones are not the original Samsung version, and their quality is terrible.

[random] id=64b7d7f4ac92ee152b568bd408ccc876 | 1 stars | 1 It is quite uncomfortable, hurts the ear and does not secure
2 Phones cannot connect to the device
3 It charged for 4h and the battery only lasted more hours'),
    (87, 'Wrong voltage received', 'Order fulfillment', 'voltage, 220, 110v, 110, wrong voltage, volt, 127v, voltage came', 27, 0.3, 0.4, 1.15, 85.2, '[nearest] id=bc44724238658e1385b44181ccc68891 | 1 stars | I bought the product at voltage 220 and it came at voltage 110. How do I fix this?

[nearest] id=b373101437627ce7029f814f490b8f5d | 1 stars | Dear all, my order was for the Waterpik 110 V product and the product was delivered at 220 V. How do I proceed with the replacement?  
Sincerely
Flavius

[nearest] id=66f90d19664a94f6201c402a21b0dd78 | 1 stars | I bought 127V and received 220V and now it''s a soap opera to exchange!

[nearest] id=e42f269a8a2e0541af042056181bb0c1 | 1 stars | I''m trying to replace my product. I ordered a 220-volt waterpik and they delivered it at 110 volt. Selling is easy, but you can''t talk to anyone about replacing it.

[nearest] id=30f8b4fb4c49ac678eba2e310fdf909a | 1 stars | My product came out wrong, the voltage I ordered was 127v and they sent 220, which is useless for me. I have already requested a replacement through the Lannister website but I still get no response. I feel hurt.

[random] id=af16f22d69b1898ad689d1b9f54f0ebf | 1 stars | The advertisement does not specify the product voltage,

[random] id=5e57b951863050e69fd82e9577d52ecf | 2 stars | Excellent quality product but the voltage came in different! I informed Lannister .com before shipment Enesio so they sent me 110 instead of 220v

[random] id=9e32048d4a6dd0e8704ad96cc087cc67 | 1 stars | Product arrived with the entire package crumpled, invoice correct (with 110v), but the product is 220v.

[random] id=3c15004ee749e593c6ee0613d1c96d86 | 1 stars | I will file a complaint with Reclameaqui because, despite being informed that they sent me a product with the wrong voltage (I ordered 110V and they sent 220V), I filed a complaint and was not given any explanation

[random] id=251b344715961015d23a5bb77927bcd6 | 1 stars | Dear

The sheet voltage came in wrong, correct 110v. How to proceed now? 

act'),
    (88, 'Mixed feedback on delivery timing and item received', 'Needs splitting', 'delivered time, time, time product, time time, arrive time, features, product features, delivery time', 26, 0.2, 0.4, 1.54, 46.2, '[nearest] id=30c56289579f41b917796fab29d1e822 | 2 stars | The product is not delivered on time.

[nearest] id=4f3650278a96ae7bc5ca30316a2e2fc3 | 1 stars | did not deliver product on time

[nearest] id=9a1502407ccaab2ed1dec189e881d004 | 2 stars | Delivery made on time, but the product delivered was not the one purchased. I am trying to resolve the situation.

[nearest] id=d25026282e14fc531f0711246e121cc2 | 2 stars | It was delivered on time, but the product with the features I bought was not delivered.

[nearest] id=d25026282e14fc531f0711246e121cc2 | 2 stars | It was delivered on time, but the product with the features I bought was not delivered.

[random] id=6d36eb684a05a8650da2007ea6f5714f | 2 stars | Even though it was on time, I didn''t like the delivery time being so long, and because I bought other products and the delivery was made separately

[random] id=a27b9618826c2d3ebd325038fa9459c2 | 2 stars | THE STORE DELIVERED ON TIME BUT THE PRODUCT WAS NOT WHAT I EXPECTED, THE WEBSITE IMPLIED IT WAS DIFFERENT.

[random] id=d90f920d62afa397559f1e46240c2a84 | 1 stars | Always by Shop time. Printing when we view the item on the website is printed as fabric and not vinyl.

[random] id=305f7cbe3fcbe1bfd677c375b4134b65 | 2 stars | Delivery on time, but in a certain place they didn''t even know where the product was, so it doesn''t provide reliability to the customer.

[random] id=b18204ed1b39d84c36cca10a2b45643d | 2 stars | It''s the first time a product hasn''t arrived on time'),
    (89, 'Customer still requesting delivery', 'Delivery', 'want product, request delivery, product want, want, want receive, delivery product, like receive, product need', 26, 0.2, 0.4, 1.12, 88.5, '[nearest] id=7b6cf1c09041a79e596a1f1793790c13 | 1 stars | I would like to receive my product

[nearest] id=e66519e74b589ccbe8d1d0fcbfee5ea3 | 1 stars | I want my product delivered

[nearest] id=a6e1777b6cca15371c80caa3a94a48ca | 1 stars | I want to receive the product.

[nearest] id=f117a73a43ff183f1f7e21143de5582e | 1 stars | I want my product

[nearest] id=2cdd1f60be27bdfbffa32251283edd2a | 1 stars | I want my product

[random] id=7f8e7335eee38d7795cce682b7cc78c3 | 1 stars | I kindly ask you to expedite the delivery of this product.

[random] id=235de7321135c2de7e448bd21e2041ba | 1 stars | WOW, I JUST WANTED MY PRODUCT

[random] id=a6dea176cd71099259adf97fa0877051 | 1 stars | I REQUEST DELIVERY OF THE PRODUCT I WOULD NOT DO BUSINESS WITH THIS COMPANY AGAIN

[random] id=7092128e42e819a5c1b9e70216564dfc | 1 stars | I want my product

[random] id=9bea28503e4287035f1faba4605b57cb | 2 stars | I would like to receive my product that until now has not'),
    (90, 'Poor fabric quality', 'Product quality', 'fabric, material, quality, didn like, material photo, photo, looks, product fabric', 25, 0.2, 0.3, 1.32, 68, '[nearest] id=4224d0c931babea1bb3096c15f9bbc97 | 2 stars | The fabric is not of the best quality. I will not buy this product again.

[nearest] id=e2ac6f5dcb7c5448e7b1325bbf763454 | 1 stars | I found the product quality much lower than what I detailed in the information. I didn''t like the quality of the fabric.

[nearest] id=a53ff6f163d0244869e24916c34fc157 | 1 stars | I didn''t like the product. Very bad fabric

[nearest] id=d36c41b88586fe863a44db0d0e84effe | 2 stars | I thought the fabric was better, very thin

[nearest] id=ec4287226cc7cd25a479a4f1d44cff42 | 2 stars | Terrible product of poor quality, horrible fabric, not the same as in the photo. 
\I do not recommend this product

[random] id=56c6c12a05e68f6821ccc9d8f264d3f3 | 1 stars | I didn''t like the terrible fabric

[random] id=54ab2c93b4a5673adc8441eb1d4ee3a0 | 1 stars | I found the fabric very thin and very simple, I don''t know, it looks homemade, the cushion that came had a big line in the finish, I had to cut it. I didn''t like it.

[random] id=3efde455a70acf9ae06ff5d508ec843e | 1 stars | Very poor quality product. The macaw is soft and stays when you put on clothes (I wore few of my husband''s dress shirts) even though they are not heavy, they still get crooked. TERRIBLE

[random] id=15adf707ac81c7f8b8858abcb850198a | 1 stars | product with poor-quality fabric... the blue color was more expensive and lacks quality... soft fabric and doesn''t look tidy

[random] id=a49d63cb074606640ecb874d01d3a3bb | 1 stars | Very low quality product, very thin fabric, has nothing to do with ? FUZZY ? In my opinion, if it had been sold for 20.00 it would still be expensive, very poorly made!!'),
    (91, 'Payment collected before order received', 'Refunds & billing', 'paid installment, installment, paid, paid installments, installments, don receive, installment product, paying', 25, 0.2, 0.3, 1.12, 88, '[nearest] id=282b39000a7e0fc8985b455fd576e8f3 | 1 stars | I have already paid the first installment and it still hasn''t arrived

[nearest] id=ffa9dcc605393c4ed10ff13d843b1200 | 1 stars | I already paid the first installment today and I still don''t receive the product, I have already canceled the purchase.

[nearest] id=7fe16181a915fdeea516b34c0f686b80 | 1 stars | I bought a product and it''s already been over a month, I already paid the first installment and nothing from the product, I hope you solve my problem because the delivery deadline has passed, I await a response. .

[nearest] id=3f2cfb774596b4d4c46e024ed0a9aba9 | 1 stars | I have already paid the first installment and nothing for my product

[nearest] id=313e0001fd476237683dbe4b126fa1c1 | 1 stars | My products are delayed, I have already paid the installment and nothing has arrived.

[random] id=cf8b1d583ff8331ba7081950d34556c3 | 1 stars | I bought, paid, and received nothing

[random] id=eb060cbe33d1c65b61b1afb9a1f1f514 | 2 stars | you pay and don''t receive

[random] id=7573b5da2323ad6070158c8185e7fc80 | 1 stars | Still waiting to arrive and nothing to arrive, I have already paid

[random] id=92f0e53dd0927a1e8d0c6a4c0963632d | 1 stars | I need to receive it, it''s already paid, there was a numbering error in the property, already corrected, please help me...

[random] id=3b0b9d517801546d80cc47ccc82665ba | 1 stars | A month ago I made the purchase and I''m paying for something I don''t have, absurd'),
    (92, 'Mixed issues with pendant light orders', 'Needs splitting', 'pendant, ceiling, delivered units, units order, yellow pendant, yellow, ordered sets, bought yellow', 24, 0.2, 0.3, 1.17, 83.3, '[nearest] id=bd506ef53b776732dab2a5866ad54f31 | 1 stars | I bought two pendants, the single and the double, but they only delivered the single. I am waiting for the delivery of the other goods

[nearest] id=5b14c151dac1c3e27a55c5c512a684b0 | 1 stars | I received the pendant defective, broken.

[nearest] id=cff3db90505b20d04332abd013f1d1e4 | 1 stars | I bought 2 units of the pendant lamp but only 1 was delivered, awaiting return.

[nearest] id=f6109ca3020f7bf2dc87d5b7fcf7b23a | 1 stars | I bought 3 units of the pendant, only 1 has come so far and still haven''t received any response, so far I can''t make any review

[nearest] id=71e406af5efbb3faed1f3910278317bf | 1 stars | I bought a ceiling light with crystal and two pendants; the email sent me states it was delivered, but I didn''t receive the pendants, only the ceiling light.

[random] id=b1a6979a01d70c35bbf0b19c89959f6a | 1 stars | I bought a pendant and it never arrived, I bought it on January 6th, today is the 8th of Fervereiro and nothing.

[random] id=91d696370490d901858c8492475a2cde | 2 stars | The product came without an important piece to attach the pendant to the ceiling. I had to "turn around" to get a similar piece that is not the same as the one shown in the ad photo. I consider it misleading advertising.

[random] id=32a4d7435c2a60b73f6c0d7cc358ae90 | 1 stars | I bought the YELLOW pendant and it came in stainless steel.

[random] id=29255d7dbc4189970c11c89f01a0e7e2 | 1 stars | Good evening! I bought a yellow pendant. I received it BLACK! I have already requested a return and so far nothing!

[random] id=4039d8ade3362d2c2005e10e7648e04e | 1 stars | In January, I made a purchase of a Set of 3 Tom Dixon Pendants with White Wood Finish, scheduled for delivery on 02/15, and today is 02/19 and it has not been delivered so far. I want a statement!!'),
    (93, 'No comment or opinion given', 'No specific issue', 'comments, opinion, prefer, say, comment, comments don, received comments, opinion soon', 24, 0.2, 0.3, 1.04, 95.8, '[nearest] id=0c3e2fed0dd7aafa291526c7a3ff8312 | 1 stars | No comments

[nearest] id=0c9b49996ebf383d2054271313c2ee81 | 1 stars | No comments

[nearest] id=0b00941c6eac6a6ab86086768dc6af01 | 1 stars | no comments

[nearest] id=3ff3dbaabd3e6358b4e794e75855b5b2 | 1 stars | No comments

[nearest] id=b7c91daaff3a57561cb88809055b3963 | 1 stars | No comments

[random] id=450aa5995520172b6866a38bdf36792e | 1 stars | No comments.

[random] id=7448803c1349dcac10aee2e315989fc5 | 1 stars | I have no interest

[random] id=6553387898aa41aaf1fb71231e116ba2 | 1 stars | I don''t even know what to say!!

[random] id=2c9eac63112b72ae2dd2102b056bf942 | 1 stars | no comment

[random] id=407cb41006169524572acbd79a60033d | 1 stars | no opinion'),
    (94, 'Order not received at time of review', 'Delivery', 'product delivered, delivered product, delivered date, delivered, date product, day product, mentioned product, delivered left', 23, 0.2, 0.3, 1.09, 91.3, '[nearest] id=8ae9ef00a1852b18a90981a10dd71770 | 1 stars | The product has not yet been delivered

[nearest] id=904ef5dec8f1fd936b1d1e6ca050542c | 1 stars | The product has not yet been delivered

[nearest] id=7ccb1f433d8aa5131f3d1138a1733e42 | 1 stars | The product has not yet been delivered

[nearest] id=32dc5fcb61499924e36ff592a3465e5a | 2 stars | The product has not yet been delivered

[nearest] id=dd1deb7faf933a2bd44dd10cdfa9a953 | 1 stars | the product has not yet been delivered

[random] id=a3bc63a62749ade8bbe45ffc57138251 | 1 stars | The product has not been delivered to this day

[random] id=34627ca3730eb4422f0d0990ac1c3312 | 1 stars | Product has not yet been delivered!

[random] id=7ef9b60a9b60ff4b7747e54e84fdbbd8 | 1 stars | Purchase made more than 10 days ago and has not yet been delivered

[random] id=6d264eb283921838c33401432e6eaa71 | 1 stars | the products have not yet been delivered

[random] id=ac53d1065178f2b57173c882c858e212 | 1 stars | Please check, as the product has not yet been delivered'),
    (95, 'Mixed issues with chandelier orders', 'Needs splitting', 'chandeliers, bought chandeliers, ball, half, expecting, came completely, pendant, completely', 22, 0.2, 0.3, 1.23, 77.3, '[nearest] id=2a02b64ff6df86ef9893a8dc2b353094 | 1 stars | I bought two chandeliers and only received one

[nearest] id=dbbc65f2516ab879972fc29a544e2f7b | 1 stars | I only received one chandelier and bought two, note that two came and I only received one

[nearest] id=3ff987255c492122c3cb6ee3d5a34819 | 1 stars | I bought 2 chandeliers and only received 1 and it says how my product was delivered but it wasn''t

[nearest] id=1e62f9d5cf5ccb955bfee492ab431d59 | 1 stars | I only bought one chandelier, and I bought 2 and I''m waiting.

[nearest] id=d476b60011094d5e08f5b5caad8a0f07 | 1 stars | I ordered 3 chandeliers, first one arrived, two days later the second arrived, and the third never arrived.

[random] id=3c58af2d366f0c4aeee1d4273b12d9f4 | 2 stars | The chandelier came without the bulbs

[random] id=4e7c430d4113e190961a9f2c7ff228a0 | 1 stars | I did not receive the ball chandelier, the painting was delivered.

[random] id=347e3116a7cebff8c6f9ea10817a3dc9 | 1 stars | The chandelier came completely broken, the glass arrived shattering all the way

[random] id=b1c08a737850987bb66fbe9449dfe54a | 2 stars | It came in the wrong color. They sent the chandelier orange instead of yellow.

[random] id=a739df30eca7445d0f52e638206e3af3 | 2 stars | I didn''t like the store''s one because I tried to cancel that order and exchange it for another chandelier, and the store wouldn''t accept it.'),
    (96, 'Fewer units received than ordered', 'Order fulfillment', 'tires, tire, inch, rim, 17, 90, 19, rear', 22, 0.2, 0.3, 1.41, 59.1, '[nearest] id=6ce2c486adad69ec68db3ee3a436417d | 1 stars | My ORDER WAS TWO TIRES, and only one was delivered. I''m waiting for your deadline, but I''d like to know if that''s really the case. If one arrives and then another, since I only received one. I''m waiting for a response. Thank you

[nearest] id=e77d654fb4e8aca0fb07ebb57d5b58a1 | 2 stars | I only received one item, the other tire did not arrive, I received one tire

[nearest] id=b81b6fd1169f65bd6eb77802ae8c30fd | 1 stars | I bought two tires, paid for two tires, ordered and paid for two tires. I received an invoice at home for both tires, but only one tire inside the package. 
I await a statement on this matter

[nearest] id=69e8416f1f41d33a8d210dcd363a4780 | 1 stars | I bought 2 tires but only 1 was delivered on 06/10/17 and the goods invoice listed both of them. Now I have to wait until 06/12 to file a complaint since the website does not offer this type of s.

[nearest] id=a3c9752b221c4ae7d350d2ec3a4ce1ea | 2 stars | The tires I bought only came from two of the four I bought

[random] id=b204e6e1e01d5ad3cbe74b2c6399b492 | 2 stars | One of the tires didn''t align, the tread is off-center, I can only use it as a spare tire

[random] id=ae189ffeb813482725348ec22b920d41 | 1 stars | Adc. to the cart 2 tires separately. Since it is the same store, they combined 1 invoice and 1 shipment. However, only 1 tire arrived. Where the weight is listed on the 11k note for the 2 and the clearance 5k. That is, only 1 arrived

[random] id=e2d1947e82d9ed397e5b0d3d70631c81 | 1 stars | I bought two tires (front and rear) but only received the rear.

[random] id=7c1a6d0bf40b09bc3983e23b7309eedf | 1 stars | A lot of difficulty and delay in delivery. and they still haven''t fully delivered the kit of 4 purchased tires, even though the first payment has already been made

[random] id=7583d83b14329a15f0ef09909ff92983 | 1 stars | I bought the four-tire kit. 
The delivery was made late.. and when I received it, only 2 units arrived. 

Depressing.'),
    (97, 'Item sold while out of stock', 'Stock availability', 'available, unavailable, product available, product unavailable, notify product, unavailable product, longer available, notify', 22, 0.2, 0.3, 1.14, 86.4, '[nearest] id=6618f85cda09db2b6c7d3267aa0fd751 | 1 stars | Product available for purchase, but is no longer available at the time of delivery

[nearest] id=179eb58d89cacb452762401af33c7a42 | 1 stars | More than 30 days after the purchase, I received an email informing me that the product I bought was no longer available. Simply a disregard for the consumer and a regrettable service.

[nearest] id=4a812193dda460d6ca601031b16aeafa | 1 stars | I find it absurd to buy a product that claims to be available and not receive it !! Please check, as this is not the first time this has happened. I demand a convincing answer!! I await urgent contact!

[nearest] id=48f8b879f448950c59d9cfc3bcfbda10 | 1 stars | Should someone from the company contact you to let us know if the product is no longer available

[nearest] id=117974fddf6d2606e4265f0936e6941f | 2 stars | The product should not be listed as available if it is not available.

[random] id=97bfe9ed0eb904b254d69b44c18ed69a | 1 stars | Checking the app, in the "my orders" menu, it says the product is unavailable, but the site has the product for sale; I can''t understand!!

[random] id=a6a88f35f2bd9a9e7157f821589794f3 | 1 stars | Listing and selling unavailable products

[random] id=64186713b23cd11ae84fe3e656947848 | 2 stars | THE SITE VALIDATES THE PURCHASE AND AFTER PAYMENT, I RECEIVE THE INFORMATION THAT THE PRODUCT IS UNAVAILABLE.

[random] id=87293f8c688f51cdff4e02419ce09260 | 1 stars | It took too long to notify me that the product is unavailable!!

[random] id=d3b9ad724de8c4f84a0d43f49dd40440 | 1 stars | product unavailable'),
    (98, 'Wrong product received', 'Order fulfillment', 'bought product, product sent, tab, waterfall, product received, dissatisfied bought, bought, outraged', 20, 0.2, 0.3, 1, 100, '[nearest] id=3ae3033b9e3bc60dbcdd4a06dfe9781d | 1 stars | I bought one product and received another. I have already requested a refund and refund, but I still haven''t received a response.

[nearest] id=19dd5005f77dcb74f0536f6643f35567 | 1 stars | I bought one product, they sent another

[nearest] id=0a17a80d17d08afa96fcf81a39c32c62 | 1 stars | I bought one product and was sent another. I am returning the product for a refund of the amount paid

[nearest] id=1856e1f2326a0ce3da86525e55b5c056 | 1 stars | I bought two products and received one. Dissatisfied with the purchase. That never happened to me.

[nearest] id=714a149c99fc2591ded13a91bc8a7c9d | 1 stars | I bought one product and received another

[random] id=fa5ef385f55f39cd39b7799c3ad89ff0 | 1 stars | I feel wronged because I bought one waterfall and received another, and this is misleading advertising, you put a photo of a waterfall and deliver another one, I want to return it or exchange it for the one I bought or my money from

[random] id=550abda514bc282356bb790af8551530 | 1 stars | I bought one product and received a completely different one. I have been trying for a refund for two days and without success.

[random] id=c7c7c3ed6299f3729ffd0fca366c04fc | 1 stars | I ORDERED ONE THING, THEY SENT ANOTHER, EVEN WITH A LOWER PRICE. ANYWAY, THEY DIDN''T EVEN CONSULT ME ABOUT ....

[random] id=8dddc16862dd2d3727a01cb76f36dae6 | 1 stars | I bought a pet car cover and a double tab, I only received the double tab!! I''m outraged and upset!! What a lack of attention this is... I''ve already filed complaint protocols and no one gives me any feedback.

[random] id=935f54cc5e1cd35057a85f0fd8b986f2 | 1 stars | I bought one product and received another. I am trying to contact the supplier, but so far I have not received a response.'),
    (99, 'Customer requests an expected delivery date', 'Customer support', 'like know, know, know receive, know product, like response, like, receive like, receive', 20, 0.2, 0.3, 1.1, 90, '[nearest] id=1ff86f2ca823caab2e02507d2633081d | 1 stars | I would like to know when my product will arrive? 
Since the scheduled delivery date has already passed, I would like a response, I am waiting!

[nearest] id=3f84b2bb19631ea4b16f362d53501721 | 2 stars | I would like to know when my product arrives?

[nearest] id=3b285871aa42196b481071f6744e0866 | 1 stars | I want to know when my product will arrive; so far they won''t deliver it and it''s already past the date again.

[nearest] id=aacf6f81f78d28d3b1da243e211605c4 | 1 stars | I want to know when I will receive my order.

[nearest] id=b16247154a847628ebdb31518a9d7a39 | 1 stars | So far, my product is annoyed, I would like to know when I will receive it...

[random] id=ed705dc6d6ac85100ac9136c5c59caf2 | 2 stars | I would like to know when I will receive my order, because I think if it was delivered, there is no way to receive, there must be other attempts. I await a response.

[random] id=ced71848bfb6eda5019cc1a383de0d2d | 1 stars | I wanted to know when the product will be delivered, since it has already been paid for and nothing so far...

[random] id=5fa697d9d63910a0c0c41de7facf057a | 1 stars | I bought 3 products and only 2 arrived. I''ve been trying to contact you for days and can''t. When will the other product be delivered?

[random] id=71fe980e19f71e249d44431096726b19 | 1 stars | In this list of my products, there are 4 and so far only 2 have arrived. I would like to know when the other 2 and Coberdron will be delivered

[random] id=be5bbec6c7ea12ed591ab679f1adc377 | 1 stars | Hello. I received half of the order. Only the pizza pan came. I would like to know when the rest will arrive.'),
    (-1, 'Unclassified', 'Unclassified', NULL, 3315, 30.9, NULL, 1.19, 81, '[nearest] id=fe270df00abcb5c39fc7385143a12167 | 1 stars | I bought the product and it was not delivered, the delivery deadline was until 03/30/17, I called to file a complaint, and they still called me back and to this day, 04/03/2017, they have not contacted me!

[nearest] id=86180d28009805b29dafecb0a672d273 | 1 stars | I did not receive my product, the maximum delivery deadline was 03/26/17, I made the purchase on 3/18 and so far I have not received any response from the company, total neglect, outraged

[nearest] id=863d79e11d1f11c455213ff65cfd9202 | 2 stars | The store asked for almost a month to deliver and even delayed the product delivery. 
And we have not received the product...

[nearest] id=e3bcf6fcda1b6e45d4a17e553bebe21f | 1 stars | I am very upset that I did not receive my product. I received an email saying there was a problem with the delivery but no one answers me what the problem was or if the product will still arrive.

[nearest] id=4a7118b1f9c3d06869e0cd9d5c1b4ccb | 1 stars | My product did not arrive, it is delayed.

[random] id=85d4da15aa2657f044efe9a8dcf60e73 | 2 stars | I bought 2 products, only 1 arrived. Waiting for a response.

[random] id=f9afa9dcf934e20ff37a7c3572bd653c | 1 stars | The deadline to receive the product was 02/19, but to this day there hasn''t been any sign of it; I had been trying to contact you for days, and yesterday I received a call from the company telling me to wait. Let''s see

[random] id=23b4bc2bed27abb066272d560caa7c5b | 2 stars | I requested the return but the 48 hours have passed and I still haven''t received a response.

[random] id=9314d6f9799f5bfba510cc7bcd468c01 | 2 stars | I WOULD LIKE TO KNOW WHAT HAPPENED, I ALWAYS RECEIVED IT AND THIS PURCHASE HAS NOW DISAPPOINTED ME

[random] id=f397d24f7d2e29bef955d50c54bcf0dd | 2 stars | I received it properly, on time. The store deserves congratulations regarding logistics, but the product is not of good quality.')
ON CONFLICT (problem_id) DO NOTHING;

-- Existing reviews receive NULL in these columns until the review-level import.
ALTER TABLE public.order_reviews
    ADD COLUMN IF NOT EXISTS review_comment_title_en text,
    ADD COLUMN IF NOT EXISTS review_comment_message_en text,
    ADD COLUMN IF NOT EXISTS translation_status text,
    ADD COLUMN IF NOT EXISTS source_row integer CHECK (source_row >= 0),
    ADD COLUMN IF NOT EXISTS analysis_status text,
    ADD COLUMN IF NOT EXISTS problem_id integer REFERENCES public.complaint_topics (problem_id),
    ADD COLUMN IF NOT EXISTS topic_probability double precision CHECK (topic_probability BETWEEN 0 AND 1);

COMMIT;

SELECT COUNT(*) AS topic_rows,
       SUM(n_negative_comments) AS comments_in_saved_run,
       SUM(n_negative_comments) FILTER (WHERE problem_id = -1) AS unclassified_comments
FROM public.complaint_topics;
