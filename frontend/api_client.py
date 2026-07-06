import os
from typing import Any

import requests
import streamlit as st


def api_base_url() -> str:
    try:
        secret_url = st.secrets.get("API_BASE_URL", "")
    except Exception:
        # 로컬 개발에서는 secrets.toml이 없어도 환경변수/기본 URL로 실행한다.
        secret_url = ""
    return str(secret_url or os.getenv("API_BASE_URL", "http://localhost:8000")).rstrip("/")


class ApiError(RuntimeError):
    pass


def request(method: str, path: str, **kwargs: Any) -> Any:
    try:
        response = requests.request(
            method,
            f"{api_base_url()}{path}",
            timeout=15,
            **kwargs,
        )
    except requests.RequestException as exc:
        raise ApiError("백엔드에 연결할 수 없습니다. FastAPI 실행 상태를 확인해 주세요.") from exc

    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise ApiError(f"요청 실패({response.status_code}): {detail}")
    if response.status_code == 204:
        return None
    return response.json()


def get_movies() -> list[dict]:
    return request("GET", "/movies")


def create_movie(payload: dict) -> dict:
    return request("POST", "/movies", json=payload)


def delete_movie(movie_id: int) -> None:
    request("DELETE", f"/movies/{movie_id}")


def get_reviews(movie_id: int | None = None, limit: int = 10) -> list[dict]:
    params = {"limit": limit}
    if movie_id is not None:
        params["movie_id"] = movie_id
    return request("GET", "/reviews", params=params)


def create_review(payload: dict) -> dict:
    return request("POST", "/reviews", json=payload)


def delete_review(review_id: int) -> None:
    request("DELETE", f"/reviews/{review_id}")
