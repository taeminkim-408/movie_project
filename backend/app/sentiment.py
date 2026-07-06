from dataclasses import dataclass
from functools import lru_cache
import logging

from .config import get_settings

logger = logging.getLogger(__name__)

POSITIVE_WORDS = {
    "감동", "강렬", "긴장감", "놀랍", "대단", "몰입", "명작", "사랑", "신선",
    "완벽", "웃음", "인상적", "재미", "좋", "최고", "추천", "훌륭",
}
NEGATIVE_WORDS = {
    "별로", "실망", "아쉽", "지루", "최악", "후회", "낭비", "억지", "답답",
    "엉성", "불편", "뻔", "싫", "졸리",
}


@dataclass(frozen=True)
class SentimentResult:
    label: str
    score: float
    confidence: float
    model: str


class LexiconAnalyzer:
    name = "moodie-korean-lexicon-v1"

    def predict(self, text: str) -> SentimentResult:
        normalized = text.lower()
        positive = sum(normalized.count(word) for word in POSITIVE_WORDS)
        negative = sum(normalized.count(word) for word in NEGATIVE_WORDS)
        total = positive + negative
        if total == 0:
            score = 0.5
            confidence = 0.5
            label = "중립"
        else:
            score = (positive + 1) / (total + 2)
            label = "긍정" if positive >= negative else "부정"
            confidence = score if label == "긍정" else 1 - score
        return SentimentResult(label, round(score, 4), round(confidence, 4), self.name)


class TransformersAnalyzer:
    def __init__(self, model_name: str):
        from transformers import pipeline

        self.name = model_name
        self.pipeline = pipeline(
            "text-classification",
            model=model_name,
            tokenizer=model_name,
            truncation=True,
            max_length=128,
        )

    def predict(self, text: str) -> SentimentResult:
        output = self.pipeline(text)[0]
        raw_label = str(output["label"]).upper()
        confidence = float(output["score"])
        is_positive = raw_label in {"1", "LABEL_1", "POSITIVE", "긍정"}
        score = confidence if is_positive else 1 - confidence
        return SentimentResult(
            "긍정" if is_positive else "부정",
            round(score, 4),
            round(confidence, 4),
            self.name,
        )


@lru_cache
def get_analyzer():
    settings = get_settings()
    provider = settings.sentiment_provider.lower()
    if provider in {"transformers", "auto"}:
        try:
            return TransformersAnalyzer(settings.sentiment_model)
        except Exception as exc:
            if provider == "transformers":
                raise RuntimeError(f"감성 모델을 불러오지 못했습니다: {exc}") from exc
            logger.warning("Transformers 모델 로드 실패, 어휘 모델 사용: %s", exc)
    return LexiconAnalyzer()


def analyze_sentiment(text: str) -> SentimentResult:
    return get_analyzer().predict(text)

