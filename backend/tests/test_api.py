import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SENTIMENT_PROVIDER"] = "lexicon"

from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
Base.metadata.create_all(engine)


def override_db():
    with TestingSession() as db:
        yield db


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def create_movie() -> dict:
    response = client.post(
        "/movies",
        json={
            "title": "테스트 영화",
            "release_date": "2025-01-01",
            "director": "테스트 감독",
            "genre": "드라마",
            "poster_url": "https://example.com/poster.jpg",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_movie_review_rating_flow():
    movie = create_movie()
    review_response = client.post(
        "/reviews",
        json={
            "movie_id": movie["id"],
            "author": "테스터",
            "content": "정말 재미있고 훌륭한 최고의 영화였어요.",
        },
    )
    assert review_response.status_code == 201
    review = review_response.json()
    assert review["sentiment_label"] == "긍정"
    assert review["sentiment_score"] > 0.5

    rating = client.get(f"/movies/{movie['id']}/rating")
    assert rating.status_code == 200
    assert rating.json()["review_count"] == 1

    reviews = client.get("/reviews", params={"movie_id": movie["id"], "limit": 10})
    assert reviews.status_code == 200
    assert len(reviews.json()) == 1


def test_not_found_and_validation():
    assert client.get("/movies/999999").status_code == 404
    invalid = client.post(
        "/movies",
        json={
            "title": "",
            "release_date": "not-a-date",
            "director": "",
            "genre": "",
            "poster_url": "not-a-url",
        },
    )
    assert invalid.status_code == 422

