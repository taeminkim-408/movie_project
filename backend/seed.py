import argparse
import os

os.environ.setdefault("SENTIMENT_PROVIDER", "lexicon")

from app.database import Base, SessionLocal, engine
from app.models import Movie, Review
from app.sentiment import analyze_sentiment


MOVIES = [
    {
        "title": "기생충",
        "release_date": "2019-05-30",
        "director": "봉준호",
        "genre": "드라마, 스릴러",
        "poster_url": "https://image.tmdb.org/t/p/w500/7IiTTgloJzvGI1TAYymCfbfl3vT.jpg",
    },
    {
        "title": "올드보이",
        "release_date": "2003-11-21",
        "director": "박찬욱",
        "genre": "스릴러, 미스터리",
        "poster_url": "https://image.tmdb.org/t/p/w500/pWDtjs568ZfOTMbURQBYuT4Qxka.jpg",
    },
    {
        "title": "부산행",
        "release_date": "2016-07-20",
        "director": "연상호",
        "genre": "액션, 스릴러",
        "poster_url": "https://image.tmdb.org/t/p/w500/vNVFt6dtcqnI7hqa6LFBUibuFiw.jpg",
    },
]

REVIEWS = [
    "배우들의 연기가 훌륭하고 끝까지 몰입해서 봤어요.",
    "이야기가 신선하고 연출도 정말 좋았습니다. 추천해요.",
    "긴장감이 대단해서 한순간도 눈을 뗄 수 없었어요.",
    "여운이 오래 남는 명작입니다. 다시 보고 싶어요.",
    "영상과 음악이 완벽하게 어우러져 인상적이었어요.",
    "기대가 너무 컸는지 전개가 조금 지루하고 아쉬웠어요.",
    "몇몇 장면은 억지스럽지만 배우들의 연기는 좋았어요.",
    "완전히 취향은 아니었지만 생각할 거리를 주는 영화예요.",
    "후반부가 뻔해서 실망했지만 초반 몰입감은 좋았습니다.",
    "친구와 재미있게 봤어요. 충분히 추천할 만합니다.",
]


def seed(reset: bool = False) -> None:
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        for movie_data in MOVIES:
            existing = db.query(Movie).filter(Movie.title == movie_data["title"]).first()
            if existing:
                movie = existing
            else:
                from datetime import date

                payload = movie_data.copy()
                payload["release_date"] = date.fromisoformat(payload["release_date"])
                movie = Movie(**payload)
                db.add(movie)
                db.flush()

            current_count = db.query(Review).filter(Review.movie_id == movie.id).count()
            for index, content in enumerate(REVIEWS[current_count:10], start=current_count + 1):
                result = analyze_sentiment(content)
                db.add(
                    Review(
                        movie_id=movie.id,
                        author=f"관객{index:02d}",
                        content=content,
                        sentiment_label=result.label,
                        sentiment_score=result.score,
                        sentiment_confidence=result.confidence,
                        sentiment_model=result.model,
                    )
                )
        db.commit()
        movie_count = db.query(Movie).count()
        review_count = db.query(Review).count()
        print(f"시드 완료: 영화 {movie_count}개, 리뷰 {review_count}개")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="기존 테이블을 지우고 다시 생성")
    seed(parser.parse_args().reset)

