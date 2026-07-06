from datetime import date, datetime

import streamlit as st

from api_client import (
    ApiError,
    api_base_url,
    create_movie,
    create_review,
    delete_movie,
    delete_review,
    get_movies,
    get_reviews,
)


st.set_page_config(page_title="Moodie", page_icon="🎬", layout="wide")
st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2rem;}
    [data-testid="stMetric"] {
        background: #171927; border: 1px solid #30334a; border-radius: 14px;
        padding: 14px 18px;
    }
    .movie-meta {color: #a8adbd; min-height: 3.2rem;}
    .sentiment-positive {color: #45d483; font-weight: 700;}
    .sentiment-negative {color: #ff6b7a; font-weight: 700;}
    .sentiment-neutral {color: #f2c94c; font-weight: 700;}
    </style>
    """,
    unsafe_allow_html=True,
)


def sentiment_badge(label: str, score: float) -> str:
    css = {
        "긍정": "sentiment-positive",
        "부정": "sentiment-negative",
        "중립": "sentiment-neutral",
    }.get(label, "sentiment-neutral")
    icon = {"긍정": "😊", "부정": "😞", "중립": "😐"}.get(label, "🎭")
    return f'<span class="{css}">{icon} {label} · 긍정 {score * 100:.1f}%</span>'


def fmt_datetime(value: str) -> str:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return value


@st.cache_data(ttl=5)
def load_movies() -> list[dict]:
    return get_movies()


@st.cache_data(ttl=5)
def load_reviews(movie_id: int | None, limit: int = 10) -> list[dict]:
    return get_reviews(movie_id, limit)


def clear_cache() -> None:
    load_movies.clear()
    load_reviews.clear()


st.title("🎬 Moodie")
st.caption("영화를 발견하고, 리뷰의 마음까지 읽어보세요.")

try:
    movies = load_movies()
except ApiError as exc:
    st.error(str(exc))
    st.info(f"현재 백엔드 주소: `{api_base_url()}`")
    st.stop()

total_reviews = sum(movie["review_count"] for movie in movies)
scored = [movie["average_score"] for movie in movies if movie["average_score"] is not None]
overall = sum(scored) / len(scored) if scored else None
m1, m2, m3 = st.columns(3)
m1.metric("등록 영화", f"{len(movies)}편")
m2.metric("누적 리뷰", f"{total_reviews}개")
m3.metric("평균 긍정도", f"{overall * 100:.1f}%" if overall is not None else "—")

tab_movies, tab_review, tab_recent, tab_manage = st.tabs(
    ["영화 둘러보기", "리뷰 쓰기", "최근 리뷰", "영화 관리"]
)

with tab_movies:
    st.subheader("영화 목록")
    if not movies:
        st.info("아직 등록된 영화가 없습니다. ‘영화 관리’ 탭에서 첫 영화를 등록해 보세요.")
    else:
        columns = st.columns(3)
        for index, movie in enumerate(movies):
            with columns[index % 3]:
                st.image(movie["poster_url"], use_container_width=True)
                st.markdown(f"### {movie['title']}")
                st.markdown(
                    f"<div class='movie-meta'>{movie['release_date']} · {movie['genre']}<br>"
                    f"감독 {movie['director']}</div>",
                    unsafe_allow_html=True,
                )
                if movie["average_score"] is None:
                    st.caption("아직 평점이 없습니다.")
                else:
                    st.progress(movie["average_score"])
                    st.caption(
                        f"긍정도 {movie['average_score'] * 100:.1f}% · "
                        f"리뷰 {movie['review_count']}개"
                    )

with tab_review:
    st.subheader("리뷰 등록")
    if not movies:
        st.warning("리뷰를 쓰려면 먼저 영화를 등록해 주세요.")
    else:
        movie_labels = {
            f"{movie['title']} · {movie['director']} (ID {movie['id']})": movie["id"]
            for movie in movies
        }
        with st.form("review_form", clear_on_submit=True):
            selected = st.selectbox("영화", movie_labels.keys())
            author = st.text_input("작성자", max_chars=50, placeholder="이름 또는 닉네임")
            content = st.text_area(
                "리뷰",
                max_chars=2000,
                height=150,
                placeholder="영화를 보고 느낀 점을 2자 이상 적어주세요.",
            )
            submitted = st.form_submit_button("리뷰 등록하고 감성 분석", type="primary")
        if submitted:
            try:
                result = create_review(
                    {
                        "movie_id": movie_labels[selected],
                        "author": author,
                        "content": content,
                    }
                )
                clear_cache()
                st.success("리뷰를 등록하고 감성 분석을 마쳤습니다.")
                st.markdown(
                    sentiment_badge(result["sentiment_label"], result["sentiment_score"]),
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"분석 신뢰도 {result['sentiment_confidence'] * 100:.1f}% · "
                    f"모델 {result['sentiment_model']}"
                )
            except ApiError as exc:
                st.error(str(exc))

with tab_recent:
    st.subheader("최근 리뷰 10개")
    filter_options = {"전체 영화": None}
    filter_options.update({movie["title"]: movie["id"] for movie in movies})
    selected_filter = st.selectbox("영화 필터", filter_options.keys(), key="review_filter")
    try:
        reviews = load_reviews(filter_options[selected_filter], 10)
        if not reviews:
            st.info("표시할 리뷰가 없습니다.")
        for review in reviews:
            movie_title = next(
                (movie["title"] for movie in movies if movie["id"] == review["movie_id"]),
                f"영화 ID {review['movie_id']}",
            )
            with st.container(border=True):
                left, right = st.columns([5, 1])
                with left:
                    st.markdown(
                        f"**{movie_title}** · {review['author']} · "
                        f"{fmt_datetime(review['created_at'])}"
                    )
                    st.write(review["content"])
                    st.markdown(
                        sentiment_badge(
                            review["sentiment_label"], review["sentiment_score"]
                        ),
                        unsafe_allow_html=True,
                    )
                with right:
                    if st.button("삭제", key=f"delete_review_{review['id']}"):
                        delete_review(review["id"])
                        clear_cache()
                        st.rerun()
    except ApiError as exc:
        st.error(str(exc))

with tab_manage:
    st.subheader("새 영화 등록")
    with st.form("movie_form", clear_on_submit=True):
        title = st.text_input("제목", max_chars=200)
        release_date = st.date_input(
            "개봉일", value=date.today(), min_value=date(1900, 1, 1)
        )
        director = st.text_input("감독", max_chars=100)
        genre = st.text_input("장르", max_chars=100, placeholder="드라마, 스릴러")
        poster_url = st.text_input("포스터 URL", placeholder="https://...")
        movie_submitted = st.form_submit_button("영화 등록", type="primary")
    if movie_submitted:
        try:
            create_movie(
                {
                    "title": title,
                    "release_date": release_date.isoformat(),
                    "director": director,
                    "genre": genre,
                    "poster_url": poster_url,
                }
            )
            clear_cache()
            st.success("영화를 등록했습니다.")
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))

    if movies:
        with st.expander("등록 영화 삭제"):
            st.warning("영화를 삭제하면 해당 영화의 리뷰도 함께 삭제됩니다.")
            delete_labels = {
                f"{movie['title']} (ID {movie['id']})": movie["id"] for movie in movies
            }
            target = st.selectbox("삭제할 영화", delete_labels.keys())
            if st.button("선택 영화 삭제"):
                try:
                    delete_movie(delete_labels[target])
                    clear_cache()
                    st.success("영화를 삭제했습니다.")
                    st.rerun()
                except ApiError as exc:
                    st.error(str(exc))

st.divider()
st.caption(f"Moodie · FastAPI {api_base_url()} · 모든 데이터는 백엔드에서 관리됩니다.")

