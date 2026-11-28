"""DEV ONLY: show how each missed 'mixed' development review was split and scored.

    python src/analytics/stage2/inspect_dev_errors.py cardiff            (missed 'mixed' reviews)
    python src/analytics/stage2/inspect_dev_errors.py cardiff negative   (missed 'negative' reviews; also positive, neutral/unclear)

Loads only development_labels.csv. It never loads the test labels, so it is safe to use while tuning.
"""
from __future__ import annotations

import json
import sys

import score_sentiment as ss


def main(key: str = "cardiff", only: str = "mixed") -> None:
    res = json.loads((ss.OUT_DIR / "dev_results.json").read_text(encoding="utf-8"))
    if key not in res:
        raise SystemExit(f"Run compare --models {key} first.")
    cfg = res[key]["best"]
    print(f"Settings used: {cfg}\n")

    rev = ss.load_reviews()
    dev = ss.load_labels(ss.REVIEWS_DIR / "development_labels.csv")
    d = ss._texts_for(dev["order_id"], rev).merge(dev, on="order_id")
    d = d[d["text_en"] != ""].reset_index(drop=True)

    an = ss.analyze(d["text_en"].tolist(), ss.load_scorer(key))
    shown = 0
    for (_, row), a in zip(d.iterrows(), an):
        pred = ss.decide_label(a, cfg["conf"], cfg["mix_thr"], cfg["use_sentences"])
        if row["label"] != only or pred == only:
            continue
        shown += 1
        w = a["whole"]
        print("=" * 90)
        print(f"{row['order_id']}   Heba: {row['label']}   model rule: {pred}")
        print(f"TEXT: {a['text']}")
        print(f"whole text -> neg {w['negative']:.2f}  neu {w['neutral']:.2f}  pos {w['positive']:.2f}")
        for part, p in zip(ss.split_sentences(a["text"]), a["sentences"]):
            print(f"  part: {part[:110]!r}\n        neg {p['negative']:.2f}  neu {p['neutral']:.2f}  pos {p['positive']:.2f}")
    print(f"\n{shown} '{only}' development reviews were not predicted as '{only}'.")


if __name__ == "__main__":
    main(*(sys.argv[1:3] or ["cardiff"]))
