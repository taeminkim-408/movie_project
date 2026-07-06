from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import Base, engine, get_db
from .models import Movie, Review
from .schemas import (
    Message,
    MovieCreate,
    MovieRead,
    RatingRead,
    ReviewCreate,
    ReviewRead,
    SentimentRead,
    SentimentRequest,
)
from .sentiment import analyze_sentiment


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Moodie 영화 리뷰 감성 분석 API",
    version="1.0.0",
    description=(
        "영화와 리뷰를 관리하고 한국어 영화 리뷰의 감성을 자동 분석합니다. "
        "`sentiment_score`는 긍정일 확률(0~1)이며 영화 평점은 이 값의 평균입니다."
    ),
    contact={"name": "Moodie Team"},
    license_info={"name": "Educational Use"},
    lifespan=lifespan,
    swagger_ui_parameters={
        "docExpansion": "full",
        "displayRequestDuration": True,
        "tryItOutEnabled": True,
    },
    openapi_tags=[
        {"name": "system", "description": "서비스 상태 확인"},
        {"name": "movies", "description": "영화 등록·조회·삭제 및 평점"},
        {"name": "reviews", "description": "리뷰 등록·조회·삭제"},
        {"name": "sentiment", "description": "저장하지 않고 감성 분석만 실행"},
    ],
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=settings.allowed_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_movie_or_404(db: Session, movie_id: int) -> Movie:
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="영화를 찾을 수 없습니다.")
    return movie


def get_review_or_404(db: Session, review_id: int) -> Review:
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="리뷰를 찾을 수 없습니다.")
    return review


def enrich_movie(db: Session, movie: Movie) -> MovieRead:
    count, average = db.execute(
        select(func.count(Review.id), func.avg(Review.sentiment_score)).where(
            Review.movie_id == movie.id
        )
    ).one()
    data = MovieRead.model_validate(movie)
    data.review_count = int(count)
    data.average_score = round(float(average), 4) if average is not None else None
    return data


@app.get("/health", tags=["system"], summary="헬스 체크")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/movies",
    response_model=MovieRead,
    status_code=status.HTTP_201_CREATED,
    tags=["movies"],
    summary="영화 등록",
    responses={422: {"description": "입력값 검증 실패"}},
)
def create_movie(payload: MovieCreate, db: Session = Depends(get_db)) -> MovieRead:
    movie_data = payload.model_dump()
    movie_data["poster_url"] = str(payload.poster_url)
    movie = Movie(**movie_data)
    db.add(movie)
    db.commit()
    db.refresh(movie)
    return enrich_movie(db, movie)


@app.get("/movies", response_model=list[MovieRead], tags=["movies"], summary="전체 영화 조회")
def list_movies(db: Session = Depends(get_db)) -> list[MovieRead]:
    movies = db.scalars(select(Movie).order_by(Movie.created_at.desc(), Movie.id.desc())).all()
    return [enrich_movie(db, movie) for movie in movies]


@app.get(
    "/movies/{movie_id}",
    response_model=MovieRead,
    tags=["movies"],
    summary="특정 영화 조회",
    responses={404: {"description": "영화 없음"}},
)
def get_movie(movie_id: int, db: Session = Depends(get_db)) -> MovieRead:
    return enrich_movie(db, get_movie_or_404(db, movie_id))


@app.delete(
    "/movies/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["movies"],
    summary="특정 영화와 소속 리뷰 삭제",
    responses={404: {"description": "영화 없음"}},
)
def delete_movie(movie_id: int, db: Session = Depends(get_db)) -> Response:
    movie = get_movie_or_404(db, movie_id)
    db.delete(movie)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get(
    "/movies/{movie_id}/rating",
    response_model=RatingRead,
    tags=["movies"],
    summary="영화 감성 평점 조회",
)
def get_rating(movie_id: int, db: Session = Depends(get_db)) -> RatingRead:
    get_movie_or_404(db, movie_id)
    count, average = db.execute(
        select(func.count(Review.id), func.avg(Review.sentiment_score)).where(
            Review.movie_id == movie_id
        )
    ).one()
    rounded = round(float(average), 4) if average is not None else None
    return RatingRead(
        movie_id=movie_id,
        review_count=int(count),
        average_score=rounded,
        average_percent=round(rounded * 100, 1) if rounded is not None else None,
    )


@app.post(
    "/reviews",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
    tags=["reviews"],
    summary="리뷰 등록 및 감성 자동 분석",
    responses={404: {"description": "영화 없음"}},
)
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)) -> Review:
    get_movie_or_404(db, payload.movie_id)
    result = analyze_sentiment(payload.content)
    review = Review(
        **payload.model_dump(),
        sentiment_label=result.label,
        sentiment_score=result.score,
        sentiment_confidence=result.confidence,
        sentiment_model=result.model,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@app.get(
    "/reviews",
    response_model=list[ReviewRead],
    tags=["reviews"],
    summary="전체 또는 특정 영화 리뷰 조회",
)
def list_reviews(
    movie_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Review]:
    query = select(Review)
    if movie_id is not None:
        get_movie_or_404(db, movie_id)
        query = query.where(Review.movie_id == movie_id)
    return list(
        db.scalars(query.order_by(Review.created_at.desc(), Review.id.desc()).limit(limit)).all()
    )


@app.get(
    "/movies/{movie_id}/reviews",
    response_model=list[ReviewRead],
    tags=["reviews"],
    summary="특정 영화 리뷰 조회",
)
def list_movie_reviews(
    movie_id: int,
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Review]:
    get_movie_or_404(db, movie_id)
    return list(
        db.scalars(
            select(Review)
            .where(Review.movie_id == movie_id)
            .order_by(Review.created_at.desc(), Review.id.desc())
            .limit(limit)
        ).all()
    )


@app.get(
    "/reviews/{review_id}",
    response_model=ReviewRead,
    tags=["reviews"],
    summary="특정 리뷰 조회",
)
def get_review(review_id: int, db: Session = Depends(get_db)) -> Review:
    return get_review_or_404(db, review_id)


@app.delete(
    "/reviews/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["reviews"],
    summary="특정 리뷰 삭제",
)
def delete_review(review_id: int, db: Session = Depends(get_db)) -> Response:
    review = get_review_or_404(db, review_id)
    db.delete(review)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/sentiment/analyze",
    response_model=SentimentRead,
    tags=["sentiment"],
    summary="텍스트 감성 분석",
)
def analyze(payload: SentimentRequest) -> SentimentRead:
    return SentimentRead(**analyze_sentiment(payload.text).__dict__)
