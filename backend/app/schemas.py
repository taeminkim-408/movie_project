from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class MovieCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["기생충"])
    release_date: date = Field(examples=["2019-05-30"])
    director: str = Field(min_length=1, max_length=100, examples=["봉준호"])
    genre: str = Field(min_length=1, max_length=100, examples=["드라마, 스릴러"])
    poster_url: HttpUrl = Field(
        examples=["https://image.tmdb.org/t/p/w500/example.jpg"]
    )

    @field_validator("title", "director", "genre")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("공백만 입력할 수 없습니다.")
        return value


class MovieRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    release_date: date
    director: str
    genre: str
    poster_url: str
    created_at: datetime
    review_count: int = 0
    average_score: float | None = None


class ReviewCreate(BaseModel):
    movie_id: int = Field(gt=0, examples=[1])
    author: str = Field(min_length=1, max_length=50, examples=["무디"])
    content: str = Field(
        min_length=2,
        max_length=2000,
        examples=["배우들의 연기가 훌륭하고 마지막까지 몰입감이 좋았어요."],
    )

    @field_validator("author", "content")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("공백만 입력할 수 없습니다.")
        return value


class ReviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    movie_id: int
    author: str
    content: str
    sentiment_label: str
    sentiment_score: float
    sentiment_confidence: float
    sentiment_model: str
    created_at: datetime


class RatingRead(BaseModel):
    movie_id: int
    review_count: int
    average_score: float | None
    average_percent: float | None


class SentimentRequest(BaseModel):
    text: str = Field(min_length=2, max_length=2000)


class SentimentRead(BaseModel):
    label: str
    score: float
    confidence: float
    model: str


class Message(BaseModel):
    detail: str

