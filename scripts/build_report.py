from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

CSS = """
@page { size: A4; margin: 17mm 16mm 18mm; }
* { box-sizing: border-box; }
body { font-family: "Malgun Gothic", "Noto Sans KR", sans-serif; color: #172033;
       line-height: 1.72; font-size: 10.5pt; max-width: 900px; margin: auto; }
h1 { color: #312e81; font-size: 28pt; border-bottom: 4px solid #8b5cf6;
     padding-bottom: 12px; page-break-before: always; }
h1:first-child { page-break-before: auto; margin-top: 60mm; font-size: 34pt; }
h2 { color: #4c1d95; font-size: 18pt; margin-top: 28px; page-break-after: avoid; }
h3 { color: #5b21b6; font-size: 13pt; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 9pt; }
th { background: #ede9fe; color: #312e81; }
th, td { border: 1px solid #cbd5e1; padding: 7px 8px; text-align: left; }
code { background: #f1f5f9; padding: 2px 5px; border-radius: 4px; }
pre { background: #111827; color: #e5e7eb; padding: 14px; border-radius: 8px;
      white-space: pre-wrap; page-break-inside: avoid; }
img { display: block; max-width: 100%; margin: 18px auto; page-break-inside: avoid; }
blockquote { border-left: 4px solid #8b5cf6; background: #f5f3ff; margin: 16px 0;
             padding: 8px 15px; color: #5b21b6; }
a { color: #4338ca; text-decoration: none; }
"""


def main() -> None:
    source = (DOCS / "REPORT.md").read_text(encoding="utf-8")
    body = markdown.markdown(source, extensions=["tables", "fenced_code"])
    html = (
        "<!doctype html><html lang='ko'><head><meta charset='utf-8'>"
        f"<style>{CSS}</style></head><body>{body}</body></html>"
    )
    html_path = DOCS / "REPORT.html"
    html_path.write_text(html, encoding="utf-8")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=str(EDGE) if EDGE.exists() else None,
        )
        page = browser.new_page()
        page.goto(html_path.as_uri(), wait_until="networkidle")
        page.pdf(
            path=DOCS / "Moodie_프로젝트_보고서.pdf",
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template="<div></div>",
            footer_template=(
                "<div style='font-size:8px;width:100%;text-align:center;color:#64748b'>"
                "Moodie · <span class='pageNumber'></span> / "
                "<span class='totalPages'></span></div>"
            ),
            margin={"top": "10mm", "bottom": "14mm"},
        )
        browser.close()
    print(f"PDF 생성 완료: {DOCS / 'Moodie_프로젝트_보고서.pdf'}")


if __name__ == "__main__":
    main()

