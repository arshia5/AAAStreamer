import importlib
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]


def _path_setting(name: str, default: Path) -> Path:
    configured = os.getenv(name)
    path = Path(configured) if configured else default
    return path if path.is_absolute() else BASE_DIR / path


SENTIMENT_MODEL_DIR = _path_setting("SENTIMENT_MODEL_DIR", BASE_DIR / "ml" / "sentiment" / "best_model")
SENTIMENT_MAX_LENGTH = int(os.getenv("SENTIMENT_MAX_LENGTH", "128"))


class SentimentModelError(RuntimeError):
    pass


def _import_runtime():
    try:
        torch = importlib.import_module("torch")
        transformers = importlib.import_module("transformers")
    except ImportError as exc:
        raise SentimentModelError("Torch/Transformers runtime is not installed in the backend environment") from exc
    return torch, transformers


@lru_cache(maxsize=1)
def _load_model():
    if not SENTIMENT_MODEL_DIR.exists():
        raise SentimentModelError(f"Sentiment model directory not found: {SENTIMENT_MODEL_DIR}")

    torch, transformers = _import_runtime()
    tokenizer_cls = getattr(transformers, "DistilBertTokenizerFast")
    model_cls = getattr(transformers, "DistilBertForSequenceClassification")

    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else "mps"
        if torch.backends.mps.is_available()
        else "cpu"
    )
    tokenizer = tokenizer_cls.from_pretrained(str(SENTIMENT_MODEL_DIR))
    model = model_cls.from_pretrained(str(SENTIMENT_MODEL_DIR)).to(device)
    model.eval()
    class_scores = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0])
    return torch, tokenizer, model, device, class_scores


def review_text(review_title: str, review_body: str) -> str:
    return "\n\n".join(part.strip() for part in (review_title, review_body) if part and part.strip())


def predict_sentiment_score(text: str) -> float:
    torch, tokenizer, model, device, class_scores = _load_model()
    inputs = tokenizer(
        [text or ""],
        truncation=True,
        padding=True,
        max_length=SENTIMENT_MAX_LENGTH,
        return_tensors="pt",
    )
    inputs = {key: value.to(device) for key, value in inputs.items()}
    with torch.no_grad():
        logits = model(**inputs).logits
    probs = torch.softmax(logits, dim=-1).cpu()
    scores_1_5 = (probs * class_scores).sum(dim=-1)
    scores_1_10 = (scores_1_5 - 1.0) / 4.0 * 9.0 + 1.0
    return round(float(scores_1_10.item()), 2)


def calculate_preference_score(rating: float, sentiment: float) -> float:
    return round((rating + sentiment) / 2.0, 2)
