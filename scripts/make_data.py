"""Create synthetic training complaints (no real people or data)."""
import csv, itertools, random
from pathlib import Path

PARTS = {
 "billing": (["I was charged", "You billed me", "My card was debited", "The invoice shows I paid", "Money was taken from my account"],
             ["twice", "after I cancelled", "the wrong amount", "for a plan I never ordered", "with an extra fee"]),
 "delivery": (["My package", "The parcel", "My order", "The replacement router", "The box you shipped"],
             ["has not arrived", "was left at the wrong address", "came damaged", "is a week late", "shows delivered but I do not have it"]),
 "service": (["The support agent", "Your staff member", "The person on the phone", "Customer care", "The technician who visited"],
             ["was rude to me", "never called back", "did not listen to my problem", "kept me waiting for an hour", "closed my ticket without helping"]),
 "technical": (["The app", "Your website", "The mobile login", "My internet connection", "The dashboard"],
             ["keeps crashing", "shows an error", "will not load", "stopped working after the update", "freezes when I click save"]),
}
PARTS["billing"][0].extend(["My refund", "The payment receipt", "My subscription renewal", "The discount on my invoice", "The monthly fee"])
PARTS["billing"][1].extend(["has not been paid back", "is missing", "was charged to my card", "is incorrect", "is higher than agreed"])
ENDINGS = ["", ".", " again", " and I need help", " since yesterday", ", please fix this", " this month"]

def noisy(text, rng):
    if rng.random() < 0.3:                      # typo: drop one letter
        i = rng.randrange(1, len(text) - 1)
        text = text[:i] + text[i + 1:]
    return text.lower() if rng.random() < 0.3 else text

rng = random.Random(42)
rows = []
for label, (starts, problems) in PARTS.items():
    combos = rng.sample(list(itertools.product(starts[:5], problems[:5], ENDINGS)), 60)
    if label == "billing":
        combos = combos[:30] + rng.sample(list(itertools.product(starts[5:], problems[5:], ENDINGS)), 30)
    rows += [{"text": noisy(f"{a} {b}{c}", rng), "label": label} for a, b, c in combos]
out = Path(__file__).resolve().parents[1] / "data/synthetic_train.csv"
out.parent.mkdir(exist_ok=True)
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["text", "label"]); w.writeheader(); w.writerows(rows)
print(f"Wrote {len(rows)} rows to {out}")
