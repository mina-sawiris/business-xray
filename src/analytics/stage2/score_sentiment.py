"""Stage 2: sentiment labels and star mismatches for Olist reviews.  Owner: Shahd.

Labels (project): positive, negative, mixed, neutral/unclear.
Models are compared on Heba's 50 development labels, ONE is frozen, then used on
the 50 test texts and on every written review.

Commands (run from the repo root):
  try            quick test of one model on your own sentences
  compare        run model(s) on the 50 development labels, tune thresholds, print accuracy
  freeze         save the chosen model + thresholds (do this BEFORE predict-test)
  predict-test   predict the 50 test texts -> test_predictions.csv  (no answers needed)
  evaluate-test  compare with Heba's test_labels.csv (only AFTER predictions are saved)
  score-all      label every written review -> review_sentiment.csv
  mismatches     text vs stars disagreements for Youssef -> star_mismatches.csv
  report         write evaluation.md from everything saved so far

Examples:
  python src/analytics/stage2/score_sentiment.py try --model cardiff --text "Great product but late"
  python src/analytics/stage2/score_sentiment.py compare --models cardiff
  python src/analytics/stage2/score_sentiment.py compare --models nlptown
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

try:                                    # Windows consoles: avoid errors on accents
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[3]
REVIEWS_DIR = ROOT / "data" / "stage2" / "reviews"
OUT_DIR = ROOT / "data" / "stage2" / "sentiment"

LABELS = ["positive", "negative", "mixed", "neutral/unclear"]
MODELS = {
    "cardiff": "cardiffnlp/twitter-roberta-base-sentiment-latest",
    "nlptown": "nlptown/bert-base-multilingual-uncased-sentiment",
}
CHUNK = 2000            # texts per progress step when scoring

# threshold grid searched on the development set
GRID_CONF = [0.5, 0.6, 0.7, 0.8, 0.9]       # confidence needed to call a text/sentence positive or negative
GRID_MIX = [0.25, 0.30, 0.35, 0.40, 0.45]   # both pos and neg above this on the WHOLE text -> mixed
GRID_SENT = [True, False]                   # also look at single sentences for mixed?


# ============================================================================ text
def _clean(v) -> str:
    return "" if pd.isna(v) else str(v).strip()


def build_text(title, message) -> str:
    """Title + comment as one text. Title gets a full stop so it counts as its own sentence."""
    t, m = _clean(title), _clean(message)
    if t and t[-1] not in ".!?":
        t += "."
    return " ".join(p for p in (t, m) if p)


# split at sentence ends, line breaks, and before contrast words ("... but ...", "however ...")
# so a single sentence like "Great product but it arrived late" is read as two parts
_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+|,?\s+(?=(?:but|however|although|though|yet|except)\b)", re.I)


def split_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in _SPLIT.split(text) if len(s.strip()) >= 3]
    return parts or ([text] if text else [])


def load_reviews() -> pd.DataFrame:
    """Heba's translated_reviews.csv + text_en / text_pt / has_text columns."""
    path = REVIEWS_DIR / "translated_reviews.csv"
    df = pd.read_csv(path)
    need = ["order_id", "review_score", "review_comment_title", "review_comment_message",
            "review_comment_title_en", "review_comment_message_en", "translation_status"]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise SystemExit(f"translated_reviews.csv is missing columns {missing}.\nIt has: {list(df.columns)}")
    if not df["order_id"].is_unique:
        raise SystemExit("order_id is not unique in translated_reviews.csv (expected one review per order).")
    df["text_en"] = [build_text(a, b) for a, b in zip(df["review_comment_title_en"], df["review_comment_message_en"])]
    df["text_pt"] = [build_text(a, b) for a, b in zip(df["review_comment_title"], df["review_comment_message"])]
    df["has_text"] = (df["translation_status"].astype(str).str.lower() == "translated") & (df["text_en"] != "")
    return df


def norm_label(x) -> str:
    s = str(x).strip().lower().replace("_", " ")
    if s in ("positive", "pos"):
        return "positive"
    if s in ("negative", "neg"):
        return "negative"
    if s == "mixed":
        return "mixed"
    if s in ("neutral", "unclear", "neutral/unclear", "neutral / unclear", "neutral or unclear", "neutral-unclear"):
        return "neutral/unclear"
    raise SystemExit(f"Unknown label '{x}'. Expected one of {LABELS}.")


def load_labels(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    col = next((c for c in ("label", "human_label", "sentiment", "reference_label") if c in df.columns), None)
    if col is None:
        others = [c for c in df.columns if c != "order_id"]
        if not others:
            raise SystemExit(f"{path.name}: need an order_id column and a label column. Found {list(df.columns)}")
        col = others[0]
    print(f"[{path.name}] using label column '{col}', {len(df)} rows")
    out = pd.DataFrame({"order_id": df["order_id"], "label": df[col].map(norm_label)})
    if not out["order_id"].is_unique:
        raise SystemExit(f"{path.name}: duplicate order_id values.")
    return out


# ============================================================================ models
class HFScorer:
    """Wraps a Hugging Face model. Returns {'negative','neutral','positive'} probabilities per text."""

    def __init__(self, key: str, batch_size: int = 32):
        from transformers import pipeline
        import torch
        self.key = key
        self.batch_size = batch_size
        device = 0 if torch.cuda.is_available() else -1
        print(f"Loading {MODELS[key]} on {'GPU' if device == 0 else 'CPU'} (first run downloads the model)...")
        self.pipe = pipeline("text-classification", model=MODELS[key], device=device)

    def _to_probs(self, result) -> dict:
        if isinstance(result, dict):
            result = [result]
        p = {"negative": 0.0, "neutral": 0.0, "positive": 0.0}
        for d in result:
            label, score = str(d["label"]).lower(), float(d["score"])
            if self.key == "nlptown":                    # "1 star" ... "5 stars"
                stars = int(label.split()[0])
                p["negative" if stars <= 2 else "neutral" if stars == 3 else "positive"] += score
            else:                                        # cardiff
                label = {"label_0": "negative", "label_1": "neutral", "label_2": "positive"}.get(label, label)
                p[label] += score
        return p

    def __call__(self, texts: list[str]) -> list[dict]:
        out = []
        for i in range(0, len(texts), CHUNK):
            chunk = texts[i:i + CHUNK]
            res = self.pipe(chunk, top_k=None, truncation=True, max_length=512, batch_size=self.batch_size)
            out.extend(self._to_probs(r) for r in res)
            if len(texts) > CHUNK:
                print(f"  scored {min(i + CHUNK, len(texts)):,}/{len(texts):,}")
        return out


def load_scorer(key: str):
    return HFScorer(key)


# ============================================================================ rule
def analyze(texts: list[str], scorer) -> list[dict]:
    """Score every text and every sentence once (duplicates are scored once)."""
    sents = [split_sentences(t) for t in texts]
    units = sorted({u for t, ss in zip(texts, sents) for u in [t, *ss] if u}, key=len)
    probs = dict(zip(units, scorer(units)))
    neutral = {"negative": 0.0, "neutral": 1.0, "positive": 0.0}
    return [{"text": t, "whole": probs.get(t, neutral), "sentences": [probs[s] for s in ss]}
            for t, ss in zip(texts, sents)]


def decide_label(a: dict, conf: float, mix_thr: float, use_sentences: bool) -> str:
    """Turn model probabilities into one of the 4 project labels."""
    if len(a["text"]) < 3:
        return "neutral/unclear"
    w = a["whole"]
    sents = a["sentences"] if use_sentences else []
    pos = w["positive"] >= conf or any(s["positive"] >= conf for s in sents)
    neg = w["negative"] >= conf or any(s["negative"] >= conf for s in sents)
    if w["positive"] >= mix_thr and w["negative"] >= mix_thr:
        return "mixed"
    if pos and neg:
        return "mixed"
    if pos:
        return "positive"
    if neg:
        return "negative"
    return "neutral/unclear"


# ============================================================================ metrics
def metrics(y_true, y_pred) -> dict:
    y_true, y_pred = list(y_true), list(y_pred)
    n = len(y_true)
    acc = sum(a == b for a, b in zip(y_true, y_pred)) / n if n else float("nan")
    per_class, f1s = {}, []
    for lab in LABELS:
        tp = sum(a == lab and b == lab for a, b in zip(y_true, y_pred))
        fp = sum(a != lab and b == lab for a, b in zip(y_true, y_pred))
        fn = sum(a == lab and b != lab for a, b in zip(y_true, y_pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per_class[lab] = {"precision": prec, "recall": rec, "f1": f1, "support": tp + fn}
        if tp + fn > 0 or tp + fp > 0:          # ignore labels that never appear anywhere
            f1s.append(f1)
    macro = sum(f1s) / len(f1s) if f1s else 0.0
    conf = (pd.crosstab(pd.Series(y_true, name="true"), pd.Series(y_pred, name="predicted"))
            .reindex(index=LABELS, columns=LABELS, fill_value=0))
    return {"n": n, "accuracy": acc, "macro_f1": macro, "per_class": per_class,
            "confusion": conf.to_dict()}


def confusion_df(m: dict) -> pd.DataFrame:
    return pd.DataFrame(m["confusion"]).reindex(index=LABELS, columns=LABELS).fillna(0).astype(int)


def tune(analyses: list[dict], y_true: list[str]) -> pd.DataFrame:
    rows = []
    for conf, mix, us in itertools.product(GRID_CONF, GRID_MIX, GRID_SENT):
        pred = [decide_label(a, conf, mix, us) for a in analyses]
        m = metrics(y_true, pred)
        rows.append({"conf": conf, "mix_thr": mix, "use_sentences": us,
                     "accuracy": m["accuracy"], "macro_f1": m["macro_f1"]})
    return (pd.DataFrame(rows)
            .sort_values(["macro_f1", "accuracy"], ascending=False, kind="stable")
            .reset_index(drop=True))


# ============================================================================ io helpers
def _need(path: Path, hint: str = "") -> Path:
    if not path.exists():
        raise SystemExit(f"Missing file: {path}\n{hint}")
    return path


def _save_json(name: str, obj) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def _load_json(name: str, hint: str = ""):
    p = _need(OUT_DIR / name, hint)
    return json.loads(p.read_text(encoding="utf-8"))


def _texts_for(ids: pd.Series, rev: pd.DataFrame) -> pd.DataFrame:
    m = pd.DataFrame({"order_id": ids}).merge(
        rev[["order_id", "text_en", "has_text", "review_score"]], on="order_id", how="left")
    missing = m["has_text"].isna().sum()
    no_text = (m["has_text"] == False).sum()  # noqa: E712
    if missing:
        print(f"WARNING: {missing} order_id values are not in translated_reviews.csv")
    if no_text:
        print(f"WARNING: {no_text} order_id values have no translated text (status empty)")
    m["text_en"] = m["text_en"].fillna("")
    return m


# ============================================================================ commands
def cmd_try(args):
    scorer = load_scorer(args.model)
    for t in args.text:
        p = scorer([t])[0]
        print(f"\n{t}\n  negative={p['negative']:.3f}  neutral={p['neutral']:.3f}  positive={p['positive']:.3f}")
        a = analyze([t], scorer)[0]
        print("  4-label rule (conf=0.6, mix=0.35, sentences on):", decide_label(a, 0.6, 0.35, True))


def cmd_compare(args):
    rev = load_reviews()
    dev = load_labels(_need(REVIEWS_DIR / "development_labels.csv", "Ask Heba for development_labels.csv"))
    d = _texts_for(dev["order_id"], rev).merge(dev, on="order_id")
    d = d[d["text_en"] != ""].reset_index(drop=True)
    print(f"{len(d)} development examples with text. Label counts:\n{d['label'].value_counts().to_string()}\n")

    try:
        results = _load_json("dev_results.json")
    except SystemExit:
        results = {}
    for key in args.models:
        scorer = load_scorer(key)
        analyses = analyze(d["text_en"].tolist(), scorer)
        grid = tune(analyses, d["label"].tolist())
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        grid.to_csv(OUT_DIR / f"dev_grid_{key}.csv", index=False)
        best = grid.iloc[0]
        pred = [decide_label(a, best["conf"], best["mix_thr"], bool(best["use_sentences"])) for a in analyses]
        m = metrics(d["label"], pred)
        results[key] = {"model_id": MODELS[key], "n": m["n"],
                        "best": {"conf": float(best["conf"]), "mix_thr": float(best["mix_thr"]),
                                 "use_sentences": bool(best["use_sentences"])},
                        "accuracy": m["accuracy"], "macro_f1": m["macro_f1"],
                        "per_class": m["per_class"], "confusion": m["confusion"]}
        print(f"=== {key} ({MODELS[key]}) ===")
        print("Top 5 threshold settings on the development set:")
        print(grid.head(5).to_string(index=False))
        print(f"\nBest: accuracy={m['accuracy']:.3f} ({round(m['accuracy'] * m['n'])}/{m['n']})  macro-F1={m['macro_f1']:.3f}")
        print("Confusion matrix (rows = Heba's label, columns = prediction):")
        print(confusion_df(m).to_string())
        print()
    _save_json("dev_results.json", results)
    if len(results) >= 2:
        print("Summary (development set, tuned on these same 50, so slightly optimistic):")
        print(pd.DataFrame({k: {"accuracy": v["accuracy"], "macro_f1": v["macro_f1"]} for k, v in results.items()}).T.round(3).to_string())
        print("\nPick the model with the higher macro-F1 (accuracy as tie-break), then run:  freeze --model <name>")


def cmd_freeze(args):
    res = _load_json("dev_results.json", "Run the compare command first.")
    if args.model not in res:
        raise SystemExit(f"No dev results for '{args.model}'. Run compare --models {args.model} first.")
    r = res[args.model]
    cfg = {"model": args.model, "model_id": r["model_id"], **r["best"],
           "dev_accuracy": r["accuracy"], "dev_macro_f1": r["macro_f1"],
           "frozen_at": datetime.now().isoformat(timespec="seconds")}
    _save_json("frozen_config.json", cfg)
    print("Frozen:", json.dumps(cfg, indent=2))
    print("\nDo NOT change the model or thresholds after this point. Next: predict-test")


def _frozen():
    return _load_json("frozen_config.json", "Run compare, then freeze, first.")


def _predict(texts: list[str], cfg: dict):
    scorer = load_scorer(cfg["model"])
    an = analyze(texts, scorer)
    labels = [decide_label(a, cfg["conf"], cfg["mix_thr"], cfg["use_sentences"]) for a in an]
    return an, labels


def cmd_predict_test(args):
    cfg = _frozen()
    rev = load_reviews()
    ids = pd.read_csv(_need(REVIEWS_DIR / "test_texts.csv", "Ask Heba for test_texts.csv"))["order_id"]
    t = _texts_for(ids, rev)
    _, labels = _predict(t["text_en"].tolist(), cfg)
    out = pd.DataFrame({"order_id": t["order_id"], "predicted_label": labels})
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_DIR / "test_predictions.csv", index=False)
    print(out["predicted_label"].value_counts().to_string())
    print(f"\nSaved {len(out)} predictions to {OUT_DIR / 'test_predictions.csv'}")
    print("Commit and push this file / send it to Heba BEFORE opening test_labels.csv.")


def cmd_evaluate_test(args):
    cfg = _frozen()
    pred = pd.read_csv(_need(OUT_DIR / "test_predictions.csv", "Run predict-test first."))
    key = Path(args.labels) if args.labels else REVIEWS_DIR / "test_labels.csv"
    truth = load_labels(_need(key, "Ask Heba for test_labels.csv (only after your predictions are saved)."))
    rev = load_reviews()
    d = pred.merge(truth, on="order_id", how="inner").merge(rev[["order_id", "text_en", "review_score"]], on="order_id", how="left")
    if len(d) != len(pred):
        print(f"WARNING: {len(pred)} predictions but only {len(d)} matched Heba's test labels")
    m = metrics(d["label"], d["predicted_label"])
    errors = d[d["label"] != d["predicted_label"]]
    err_list = [{"order_id": r.order_id, "true": r.label, "predicted": r.predicted_label,
                 "stars": None if pd.isna(r.review_score) else int(r.review_score),
                 "text": str(r.text_en)[:300]} for r in errors.itertuples()]
    _save_json("test_metrics.json", {"n": m["n"], "accuracy": m["accuracy"], "macro_f1": m["macro_f1"],
                                     "per_class": m["per_class"], "confusion": m["confusion"],
                                     "errors": err_list, "model": cfg["model"]})
    print(f"TEST accuracy = {m['accuracy']:.3f} ({round(m['accuracy'] * m['n'])}/{m['n']})   macro-F1 = {m['macro_f1']:.3f}")
    print(confusion_df(m).to_string())
    print(f"\n{len(err_list)} errors saved. Next: report")


def cmd_score_all(args):
    cfg = _frozen()
    rev = load_reviews()
    todo = rev[rev["has_text"]].reset_index(drop=True)
    print(f"{len(rev):,} reviews in file; scoring {len(todo):,} with translated text")
    an, labels = _predict(todo["text_en"].tolist(), cfg)
    out = pd.DataFrame({
        "order_id": todo["order_id"],
        "review_score": todo["review_score"],
        "predicted_label": labels,
        "prob_negative": [a["whole"]["negative"] for a in an],
        "prob_neutral": [a["whole"]["neutral"] for a in an],
        "prob_positive": [a["whole"]["positive"] for a in an],
        "n_sentences": [len(a["sentences"]) for a in an],
        "model": cfg["model"],
    }).round(4)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_DIR / "review_sentiment.csv", index=False)
    summary = {"rows_in_translated_file": int(len(rev)),
               "scored_with_text": int(len(todo)),
               "skipped_no_text": int(len(rev) - len(todo)),
               "status_counts": rev["translation_status"].value_counts(dropna=False).astype(int).to_dict(),
               "label_counts": out["predicted_label"].value_counts().astype(int).to_dict()}
    _save_json("scoring_summary.json", summary)
    print(json.dumps(summary, indent=2))
    print(f"\nSaved {OUT_DIR / 'review_sentiment.csv'}")


def cmd_mismatches(args):
    sent = pd.read_csv(_need(OUT_DIR / "review_sentiment.csv", "Run score-all first."))
    rev = load_reviews()[["order_id", "text_pt", "text_en"]]
    d = sent.merge(rev, on="order_id", how="left")
    pos_low = d[(d["predicted_label"] == "positive") & (d["review_score"] <= 2)].copy()
    pos_low["mismatch_direction"] = "positive_text_low_stars"
    neg_high = d[(d["predicted_label"] == "negative") & (d["review_score"] >= 4)].copy()
    neg_high["mismatch_direction"] = "negative_text_high_stars"
    out = pd.concat([pos_low, neg_high])
    out = out.rename(columns={"review_score": "stars", "text_pt": "source_text", "text_en": "translation"})
    out = out[["order_id", "stars", "source_text", "translation", "predicted_label",
               "prob_negative", "prob_neutral", "prob_positive", "mismatch_direction"]]
    out.to_csv(OUT_DIR / "star_mismatches.csv", index=False)
    print(out["mismatch_direction"].value_counts().to_string())
    print(f"\nSaved {len(out)} rows to {OUT_DIR / 'star_mismatches.csv'}")


def _md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in r.tolist()) + " |")
    return "\n".join(lines)


def cmd_report(args):
    L = ["# Stage 2 sentiment evaluation", ""]
    cfg = _frozen()
    L += ["## Frozen model", "",
          f"- Model: `{cfg['model_id']}`",
          f"- Rule: confidence >= {cfg['conf']} for positive/negative; mixed if both whole-text scores >= {cfg['mix_thr']} "
          f"or both a positive and a negative {'sentence' if cfg['use_sentences'] else '(sentence check off)'}",
          f"- Frozen at: {cfg['frozen_at']}", ""]
    try:
        dev = _load_json("dev_results.json")
        rows = [{"model": k, "n": v["n"], "accuracy": round(v["accuracy"], 3), "macro_f1": round(v["macro_f1"], 3)}
                for k, v in dev.items()]
        L += ["## Development set (50 labels, thresholds tuned here, so slightly optimistic)", "",
              _md_table(pd.DataFrame(rows)), ""]
    except SystemExit:
        pass
    try:
        t = _load_json("test_metrics.json")
        L += ["## Test set (not used for tuning)", "",
              f"- Accuracy: {t['accuracy']:.3f} ({round(t['accuracy'] * t['n'])}/{t['n']})",
              f"- Macro-F1: {t['macro_f1']:.3f}", "",
              "Confusion matrix (rows = Heba's label, columns = prediction):", "",
              _md_table(confusion_df(t).reset_index().rename(columns={"index": "true"})), "",
              "Per-class:", "",
              _md_table(pd.DataFrame(t["per_class"]).T.round(3).reset_index().rename(columns={"index": "label"})), "",
              f"### Errors ({len(t['errors'])})", ""]
        for e in t["errors"][:15]:
            L.append(f"- `{e['order_id']}` true **{e['true']}**, predicted **{e['predicted']}**, stars {e['stars']}: {e['text']}")
        L.append("")
    except SystemExit:
        L += ["## Test set", "", "_Not evaluated yet._", ""]
    try:
        s = _load_json("scoring_summary.json")
        L += ["## Full scoring run", "",
              f"- Rows in translated file: {s['rows_in_translated_file']:,}",
              f"- Scored (translated text present): {s['scored_with_text']:,}",
              f"- Skipped (no text): {s['skipped_no_text']:,}", "",
              _md_table(pd.Series(s["label_counts"], name="reviews").rename_axis("label").reset_index()), ""]
    except SystemExit:
        pass
    p = OUT_DIR / "star_mismatches.csv"
    if p.exists():
        mm = pd.read_csv(p)
        L += ["## Star mismatches (for Youssef)", "",
              _md_table(mm["mismatch_direction"].value_counts().rename_axis("direction").reset_index(name="reviews")), ""]
    L += ["## Limits", "",
          "- Only 50 development and 50 test reviews: results are noisy, read counts not just percentages.",
          "- Models read English translations; translation errors can cause wrong labels.",
          "- Cardiff was trained on tweets, not product reviews.", ""]
    (OUT_DIR / "evaluation.md").write_text("\n".join(L), encoding="utf-8")
    print(f"Saved {OUT_DIR / 'evaluation.md'}")


# ============================================================================ main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("try"); p.add_argument("--model", choices=MODELS, default="cardiff")
    p.add_argument("--text", nargs="+", required=True); p.set_defaults(fn=cmd_try)
    p = sub.add_parser("compare"); p.add_argument("--models", nargs="+", choices=MODELS, default=list(MODELS))
    p.set_defaults(fn=cmd_compare)
    p = sub.add_parser("freeze"); p.add_argument("--model", required=True, choices=MODELS); p.set_defaults(fn=cmd_freeze)
    sub.add_parser("predict-test").set_defaults(fn=cmd_predict_test)
    p = sub.add_parser("evaluate-test"); p.add_argument("--labels", help="path to test_labels.csv if not in data/stage2/reviews/")
    p.set_defaults(fn=cmd_evaluate_test)
    sub.add_parser("score-all").set_defaults(fn=cmd_score_all)
    sub.add_parser("mismatches").set_defaults(fn=cmd_mismatches)
    sub.add_parser("report").set_defaults(fn=cmd_report)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()