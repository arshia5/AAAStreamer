"""
infer_sentiment.py
------------------
Adds a `review_sentiment` column to every CSV in the dataset directory.
Uses the fine-tuned DistilBERT model from checkpoints/best_model.

Score is on a 1-10 scale computed as the expected value over the 5-class
softmax distribution, rescaled from [1,5] → [1,10]:
    score_1_5  = sum(p_i * (i+1))  for i in 0..4
    score_1_10 = (score_1_5 - 1) / 4 * 9 + 1
"""

import os
import glob
import torch
import pandas as pd
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification
from tqdm import tqdm

# ── Config ────────────────────────────────────────────────────────────────────
CHECKPOINT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkpoints", "best_model")
DATASET_DIR    = "/Users/arshia/Desktop/capstone222/dataset/dataset/2_reviews_per_movie_raw"
BATCH_SIZE     = 64
MAX_LENGTH     = 128

# Class indices map to 1-5 ordinal labels
CLASS_SCORES = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0])

# ── Device ────────────────────────────────────────────────────────────────────
DEVICE = torch.device(
    "cuda" if torch.cuda.is_available()
    else "mps" if torch.backends.mps.is_available()
    else "cpu"
)
print(f"Using device: {DEVICE}")

# ── Load model ────────────────────────────────────────────────────────────────
print(f"Loading model from {CHECKPOINT_DIR} ...")
tokenizer = DistilBertTokenizerFast.from_pretrained(CHECKPOINT_DIR)
model     = DistilBertForSequenceClassification.from_pretrained(CHECKPOINT_DIR).to(DEVICE)
model.eval()
print("Model loaded.\n")


def predict_batch(texts: list[str]) -> list[float]:
    """Return 1-10 sentiment scores for a batch of review texts.

    Uses expected value over the softmax distribution, rescaled [1,5] → [1,10].
    """
    inputs = tokenizer(
        texts,
        truncation=True,
        padding=True,
        max_length=MAX_LENGTH,
        return_tensors="pt",
    ).to(DEVICE)
    with torch.no_grad():
        logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1).cpu()                   # (B, 5)
    scores_1_5  = (probs * CLASS_SCORES).sum(dim=-1)              # (B,)
    scores_1_10 = (scores_1_5 - 1.0) / 4.0 * 9.0 + 1.0          # rescale
    return scores_1_10.round(decimals=2).tolist()


def process_csv(path: str) -> None:
    df = pd.read_csv(path)

    if "review" not in df.columns:
        print(f"  [SKIP] no 'review' column: {os.path.basename(path)}")
        return

    if "review_sentiment" in df.columns:
        print(f"  [SKIP] already has 'review_sentiment': {os.path.basename(path)}")
        return

    texts: list[str] = df["review"].fillna("").astype(str).tolist()
    sentiments: list[float] = []

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        sentiments.extend(predict_batch(batch))

    df["review_sentiment"] = sentiments
    df.to_csv(path, index=False)


# ── Main ──────────────────────────────────────────────────────────────────────
csv_files = sorted(glob.glob(os.path.join(DATASET_DIR, "*.csv")))
print(f"Found {len(csv_files)} CSV files.\n")

for csv_path in tqdm(csv_files, desc="Processing files", unit="file"):
    process_csv(csv_path)

print("\nDone. All CSVs updated with 'review_sentiment' column.")
