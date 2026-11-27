# Stage 2 sentiment evaluation

## Frozen model

- Model: `cardiffnlp/twitter-roberta-base-sentiment-latest`
- Rule: confidence >= 0.6 for positive/negative; mixed if both whole-text scores >= 0.15 or both a positive and a negative sentence
- Frozen at: 2026-11-28T01:14:32

## Development set (50 labels, thresholds tuned here, so slightly optimistic)

| model | n | accuracy | macro_f1 |
|---|---|---|---|
| cardiff | 50 | 0.76 | 0.656 |
| nlptown | 50 | 0.64 | 0.51 |

## Test set (not used for tuning)

- Accuracy: 0.720 (36/50)
- Macro-F1: 0.588

Confusion matrix (rows = Heba's label, columns = prediction):

| true | positive | negative | mixed | neutral/unclear |
|---|---|---|---|---|
| positive | 15 | 0 | 0 | 1 |
| negative | 1 | 15 | 0 | 5 |
| mixed | 3 | 1 | 6 | 0 |
| neutral/unclear | 2 | 1 | 0 | 0 |

Per-class:

| label | precision | recall | f1 | support |
|---|---|---|---|---|
| positive | 0.714 | 0.938 | 0.811 | 16.0 |
| negative | 0.882 | 0.714 | 0.789 | 21.0 |
| mixed | 1.0 | 0.6 | 0.75 | 10.0 |
| neutral/unclear | 0.0 | 0.0 | 0.0 | 3.0 |

### Errors (14)

- `08fb515ec54c34ca06b1e2268acc429c` true **mixed**, predicted **positive**, stars 3: The products were delivered on time, but two products had their color and model changed!
- `662b16dd4926c4d8c8686a306b464500` true **neutral/unclear**, predicted **negative**, stars 1: If the product was of poor quality, it would be returned.
- `81e04a215f5131c83423eb5d8d21a9a1` true **positive**, predicted **neutral/unclear**, stars 3: Deliver within the agreed deadline.
- `93bc6f18eba5e96c71ba3d04e1e8f5d4` true **negative**, predicted **neutral/unclear**, stars 3: While waiting for the product to arrive, the order was placed 1 month ago.
- `8a1e1fb0ef7e9f8fd6a0378ece8a4472` true **mixed**, predicted **negative**, stars 3: The Remote Control is not original and you need to insist a bit on the keys, but it's solving my problem.
- `a73c3ddde7053504491569e480840e6d` true **mixed**, predicted **positive**, stars 3: Beautiful kit. A bit fragile.
- `7fadb5fea409b4722158492cd408177c` true **neutral/unclear**, predicted **positive**, stars 5: However, I thought it was an original Canon cartridge for the Prixma, but even so, it was useful because the printer accepted it well; Canon usually doesn't accept it if it's not an original cartridge, but it accepted it well.
- `9743ae99d7c809d4fe6e83fe7c72cd54` true **mixed**, predicted **positive**, stars 4: It arrived quickly, within the deadline, the buckles were a bit faded.
- `df6d8b7768a047c2981bae0a24afbb01` true **negative**, predicted **neutral/unclear**, stars 1: The product has not yet been delivered and has exceeded all scheduled service dates.
- `e1aa2b3ed8e11ded2633b9a5b34321b9` true **negative**, predicted **neutral/unclear**, stars 3: The purchase was made as an original Canon cartridge, which is what I wanted, but a similar cartridge came
- `b38b4d329d985b7931f83f8bec9056d2` true **neutral/unclear**, predicted **positive**, stars 1: I look forward to your feedback!
- `30f54cfb85a2cf596ee5b7a589d3ffa0` true **negative**, predicted **neutral/unclear**, stars 2: I only received part of the order.
- `fc355d449ceaea8f858ef33c4eba83fa` true **negative**, predicted **neutral/unclear**, stars 3: I am waiting for my product to be shipped again. For the post offices,
- `8e031bfad27930ae71c54bd0ee2c0cc9` true **negative**, predicted **positive**, stars 3: Good afternoon 
My order was 2 wheys, but so far only one has been delivered. I would like to know if the other one is coming separately or if there was a shipping failure. Thank you

## Limits

- Only 50 development and 50 test reviews: results are noisy, read counts not just percentages.
- Models read English translations; translation errors can cause wrong labels.
- Cardiff was trained on tweets, not product reviews.
