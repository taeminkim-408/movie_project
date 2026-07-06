# Moodie 프로젝트 보고서

> 제출 전 표지의 팀명·이름, 배포 URL, 실제 캡처 이미지를 교체하고 PDF로 내보내세요.

## 1. 서비스 개요

Moodie는 영화 정보와 사용자 리뷰를 한곳에서 관리하고, 리뷰 등록 즉시 한국어 감성을
분석해 긍정/부정/중립과 긍정 확률을 보여주는 웹 서비스다. 사용자는 영화의 포스터,
개봉일, 감독, 장르와 리뷰 기반 평균 긍정도를 확인할 수 있다.

### 핵심 기능

- 영화 등록, 전체/상세 조회, 삭제
- 리뷰 등록, 전체/영화별 조회, 삭제
- 리뷰 등록 시 감성 분석 자동 실행
- 영화별 감성 점수 평균 및 최근 리뷰 10개 표시
- OpenAPI 기반 대화형 API 문서

## 2. 서비스 구조

![서비스 구조도](architecture.svg)

Streamlit은 상태를 영구 저장하지 않는다. 사용자가 Streamlit에서 영화 또는 리뷰를
입력하면 REST API를 호출하고, FastAPI의 Pydantic 스키마가 입력값을 검증한다. 리뷰는
텍스트 정규화·토큰화 등의 전처리와 감성 추론을 거친 뒤 분석 결과와 함께 DB에
저장된다. 조회 요청 시 FastAPI가 DB의 영화·리뷰·분석 결과를 반환하고 Streamlit이
이를 화면에 표시한다.

따라서 전체 데이터 흐름은 **입력(Streamlit) → 검증·전처리(FastAPI/분석기) →
감성 추론 → 저장(SQLite) → 조회·시각화(Streamlit)** 순서로 구성된다.

## 3. 백엔드와 API

FastAPI와 SQLAlchemy 2.0을 사용했다. Pydantic 스키마로 요청을 검증하고, 영화 삭제 시
소속 리뷰가 함께 삭제되도록 관계를 정의했다. 주요 엔드포인트는 다음과 같다.

| Method | Endpoint | 설명 |
|---|---|---|
| GET | `/health` | 상태 확인 |
| POST / GET | `/movies` | 영화 등록 / 전체 조회 |
| GET / DELETE | `/movies/{id}` | 영화 상세 조회 / 삭제 |
| GET | `/movies/{id}/rating` | 리뷰 감성 평균 조회 |
| POST / GET | `/reviews` | 리뷰 등록·분석 / 리뷰 조회 |
| GET | `/movies/{id}/reviews` | 특정 영화 리뷰 조회 |
| GET / DELETE | `/reviews/{id}` | 리뷰 상세 조회 / 삭제 |
| POST | `/sentiment/analyze` | 저장 없는 감성 분석 |

존재하지 않는 영화나 리뷰는 404, Pydantic 입력값 검증 실패는 422로 명시적으로
응답한다. 그 밖의 예기치 않은 서버 오류는 FastAPI의 기본 오류 처리에 따라 500으로
응답한다.

## 4. 데이터베이스 구조(ERD)

![데이터베이스 ERD](erd.svg)

`sentiment_score`는 긍정 클래스의 확률(0~1)이다. 부정 결과의 신뢰도가 0.9라면
긍정 점수는 0.1로 저장한다. 이 값의 영화별 평균을 0~100%로 표시하므로 서로 다른
라벨의 리뷰도 일관되게 집계할 수 있다.

## 5. 감성 분석 모델과 경량화

실제 모델 모드에서는 `cringepnh/koelectra-korean-sentiment`를 사용한다. 이 모델은
한국어 영화 리뷰 NSMC로 미세조정된 약 1억 파라미터 KoELECTRA 이진 분류 모델이며,
모델 카드 기준 테스트 정확도 90.2%, F1 90.3%다. 입력은 최대 128 토큰으로 잘라
추론 시간과 메모리를 제한했다.

시연 환경의 안정성과 실제 모델 실행을 모두 지원하기 위해 세 가지 모드를 제공한다.

1. `SENTIMENT_PROVIDER=transformers`: KoELECTRA를 반드시 로드한다.
2. `SENTIMENT_PROVIDER=lexicon`: 수 MB 이하의 규칙 기반 분석기를 사용한다.
3. `auto`: KoELECTRA 로드를 시도하고 실패하면 규칙 기반 분석기로 전환한다.

추가 경량화 후보는 ONNX Runtime 변환, INT8 동적 양자화, 요청 배치 처리다. CPU 배포에서는
ONNX INT8을 적용하면 모델 크기와 지연 시간을 줄일 수 있으나, 정확도 회귀 검증 후
적용해야 한다. 현재 구현은 포트폴리오 재현성과 무료 배포 안정성을 우선했다.

참고:

- KoELECTRA 모델: https://huggingface.co/cringepnh/koelectra-korean-sentiment
- Transformers pipeline: https://huggingface.co/docs/transformers/main_classes/pipelines

## 6. 프론트엔드

Streamlit은 영화 카드, 평균 긍정도, 영화·리뷰 등록 폼, 최근 리뷰 10개, 삭제 기능을
탭으로 구분한다. API 응답은 5초 동안만 캐시하며 등록·삭제 후 캐시를 즉시 비운다.
Streamlit 자체 파일이나 세션에는 데이터를 저장하지 않는다.

## 7. 테스트

- 영화 등록 → 리뷰 등록 → 자동 감성 분석 → 평점 집계 통합 흐름
- 존재하지 않는 영화 404
- 잘못된 날짜·URL·빈 문자열 422
- 시드 스크립트를 수동 실행해 영화 3개와 영화별 리뷰 10개가 생성되는지 확인

테스트 명령: `cd backend && pytest -q`

## 8. 배포

로컬에서는 README의 실행 절차 또는 `docker compose up --build` 명령으로 동일한
서비스를 재현할 수 있다. Streamlit Community Cloud에는
`frontend/streamlit_app.py`를 지정하고, 별도로 배포한 FastAPI 주소를 Secrets의
`API_BASE_URL`에 등록한다. 현재 제출본에 공개 배포 URL이 없다면 Streamlit Cloud
배포는 완료되지 않은 상태이며, 배포 후 아래 주소를 기입해야 한다.

- Streamlit 앱: `[배포 후 URL 입력]`
- FastAPI 문서: `[배포 후 URL]/docs`

SQLite는 단일 인스턴스 시연용이며, 운영 환경에서는 PostgreSQL과 영속 볼륨을
권장한다.

## 9. 제출 캡처

아래 이미지는 로컬 실행 서비스에서 자동 캡처했다.

### FastAPI Docs 전체

`http://localhost:8000/docs`에서 모든 태그를 펼친 뒤 브라우저 전체 페이지 캡처:

`docs/screenshots/01_fastapi_docs.png`

![FastAPI Docs 전체 캡처](screenshots/01_fastapi_docs.png)

### 서비스 동작

- `02_movie_list.png`: 영화 3개와 평균 긍정도
- `03_review_create.png`: 리뷰 등록 직후 감성 결과
- `04_recent_reviews.png`: 최근 리뷰 10개
- `05_rating_api.png`: 평점 API 응답 또는 Swagger 실행 결과

![영화 목록](screenshots/02_movie_list.png)

![리뷰 등록과 감성 분석](screenshots/03_review_create.png)

![최근 리뷰](screenshots/04_recent_reviews.png)

![평점 API](screenshots/05_rating_api.png)

## 10. 회고

프론트엔드와 백엔드의 책임을 분리하고, 모델 실패가 서비스 전체 장애로 이어지지 않게
폴백을 설계했다. 확률 의미를 DB부터 UI까지 하나로 통일한 점이 집계 오류를 줄였다.
향후에는 사용자 인증, PostgreSQL, 비동기 작업 큐, ONNX INT8 모델을 적용할 수 있다.
