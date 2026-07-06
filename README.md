# Moodie — 영화 리뷰 감성 분석 서비스

영화 정보를 관리하고, 한국어 리뷰를 등록하는 즉시 감성을 분석하는 미션 18 프로젝트입니다.
Streamlit은 화면만 담당하며 모든 영화·리뷰·분석 결과는 FastAPI와 SQLite에서 관리합니다.

## 빠른 실행

Python 3.11을 권장합니다.

```bash
# 터미널 1: 백엔드
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload

# 터미널 2: 프론트엔드
cd frontend
python -m venv .venv
# 가상환경 활성화 후
pip install -r requirements.txt
streamlit run streamlit_app.py
```

- Streamlit: http://localhost:8501
- FastAPI Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

기본 설치는 빠른 시연을 위해 경량 어휘 모델을 사용합니다. 실제 KoELECTRA 모델을 사용하려면:

```bash
cd backend
pip install -r requirements-model.txt
set SENTIMENT_PROVIDER=transformers
# macOS/Linux: export SENTIMENT_PROVIDER=transformers
uvicorn app.main:app --reload
```

`auto` 모드는 Transformers 모델을 먼저 시도하고, 패키지·모델이 없으면 어휘 모델로 안전하게 전환합니다.

## 샘플 데이터

`python backend/seed.py`는 영화 3개와 영화별 리뷰 10개(총 30개)를 중복 없이 등록합니다.
기존 DB를 비우고 다시 만들려면 `python backend/seed.py --reset`을 실행하세요.

## 테스트

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

## Docker

```bash
docker compose up --build
docker compose exec backend python seed.py
```

## 배포

1. 백엔드를 Render, Railway 등의 서비스에 배포하고 영속 디스크/운영 DB를 연결합니다.
2. Streamlit Community Cloud에서 `frontend/streamlit_app.py`를 엔트리포인트로 선택합니다.
3. Streamlit Secrets에 아래 값을 등록합니다.

```toml
API_BASE_URL = "https://배포한-백엔드-주소"
```

자세한 제출 체크리스트와 캡처 안내는 [docs/REPORT.md](docs/REPORT.md)에 있습니다.

