"""Train on synthetic data plus half the hand-written complaints, test on the other half, enforce the gate."""
import argparse, csv, json, random, sys
from pathlib import Path
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_union

MIN_MACRO_F1, MIN_RECALL = 0.75, 0.60
ROOT = Path(__file__).resolve().parents[1]

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["text"] for r in rows], [r["label"] for r in rows]

ap = argparse.ArgumentParser()
ap.add_argument("--train", default=ROOT / "data/synthetic_train.csv")
ap.add_argument("--test", default=ROOT / "data/complaints.csv")
ap.add_argument("--shuffle-labels", action="store_true", help="failure test: train a bad model")
args = ap.parse_args()

X, y = load(args.train)
Xh, Xt, yh, yt = train_test_split(*load(args.test), test_size=0.5, random_state=42, stratify=load(args.test)[1])
X, y = X + Xh * 3, y + yh * 3  # repeat real-style examples so templates do not dominate
if args.shuffle_labels:
    random.Random(1).shuffle(y)
model = Pipeline([("tfidf", make_union(TfidfVectorizer(ngram_range=(1, 2), stop_words="english"),
                                           TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)))),
                  ("classifier", LogisticRegression(max_iter=1000, C=5))]).fit(X, y)
pred = model.predict(Xt)
recalls = recall_score(yt, pred, labels=model.classes_, average=None, zero_division=0)
result = {"test_count": len(yt),
          "macro_f1": round(float(f1_score(yt, pred, average="macro")), 3),
          "recall": {c: round(float(r), 3) for c, r in zip(model.classes_, recalls)}}
result["passed"] = result["macro_f1"] >= MIN_MACRO_F1 and min(result["recall"].values()) >= MIN_RECALL
print(json.dumps(result, indent=2))
if not result["passed"]:
    sys.exit("GATE FAILED: model not saved")
(ROOT / "artifacts").mkdir(exist_ok=True)
joblib.dump(model, ROOT / "artifacts/complaint_classifier.joblib")
(ROOT / "artifacts/evaluation.json").write_text(json.dumps(result, indent=2))
print("GATE PASSED: model saved to artifacts/")
