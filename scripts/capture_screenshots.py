from pathlib import Path

from playwright.sync_api import sync_playwright
import requests


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "screenshots"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def clear_capture_reviews() -> None:
    reviews = requests.get("http://127.0.0.1:8000/reviews", params={"limit": 100}, timeout=10)
    reviews.raise_for_status()
    for review in reviews.json():
        if review["author"] == "캡처 관객":
            requests.delete(
                f"http://127.0.0.1:8000/reviews/{review['id']}", timeout=10
            ).raise_for_status()


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    clear_capture_reviews()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(EDGE) if EDGE.exists() else None,
        )
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)

        page.goto("http://127.0.0.1:8000/docs", wait_until="networkidle")
        page.screenshot(path=OUTPUT / "01_fastapi_docs.png", full_page=True)

        page.goto("http://127.0.0.1:8501", wait_until="domcontentloaded")
        page.get_by_role("heading", name="🎬 Moodie").wait_for(timeout=30_000)
        page.wait_for_timeout(2_000)
        page.screenshot(path=OUTPUT / "02_movie_list.png", full_page=True)

        page.get_by_role("tab", name="리뷰 쓰기").first.click()
        page.get_by_role("textbox", name="작성자", exact=True).fill("캡처 관객")
        page.get_by_role("textbox", name="리뷰", exact=True).fill(
            "배우들의 연기가 훌륭하고 정말 재미있는 최고의 영화였어요."
        )
        page.get_by_role("button", name="리뷰 등록하고 감성 분석").click()
        page.wait_for_timeout(2_000)
        page.get_by_role("tab", name="리뷰 쓰기").first.click()
        page.locator(
            "p:visible", has_text="리뷰를 등록하고 감성 분석을 마쳤습니다."
        ).last.wait_for(timeout=15_000)
        page.screenshot(path=OUTPUT / "03_review_create.png", full_page=True)

        page.reload(wait_until="domcontentloaded")
        page.get_by_role("heading", name="🎬 Moodie").wait_for(timeout=30_000)
        page.get_by_role("tab", name="최근 리뷰").first.click()
        page.wait_for_timeout(5_000)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=OUTPUT / "04_recent_reviews.png", full_page=True)

        page.goto("http://127.0.0.1:8000/movies/1/rating", wait_until="networkidle")
        page.screenshot(path=OUTPUT / "05_rating_api.png", full_page=True)
        browser.close()

    clear_capture_reviews()
    print(f"캡처 완료: {OUTPUT}")


if __name__ == "__main__":
    main()
