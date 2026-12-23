from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from trafilatura_strategy import scrape_trafilatura
from beautifulsoup_strategy import scrape_beautifulsoup
from validators import is_valid_content

def scrape_playwright(url: str) -> str:

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(headless=True)

        try:
            page = browser.new_page()

            # Avoid downloading unnecessary resources
            def handle_route(route):
                if route.request.resource_type in {
                    "image", "media", "font"
                }:
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", handle_route)

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=20000
            )

            if response and response.status >= 400:
                return ""

            # Allow dynamically rendered content to appear
            try:
                page.wait_for_function(
                    """() => document.body &&
                    document.body.innerText.length >= 300""",
                    timeout=5000
                )
            except Exception:
                pass

            html = page.content()

            content = scrape_trafilatura(html)

            if is_valid_content(content):
                return content

            return scrape_beautifulsoup(html)

        finally:
            browser.close()
