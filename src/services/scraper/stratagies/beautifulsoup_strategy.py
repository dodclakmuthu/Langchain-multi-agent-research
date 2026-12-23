from bs4 import BeautifulSoup
from readability import Document
from validators import clean_text, is_valid_content

def scrape_beautifulsoup(html: str) -> str:

    soup = BeautifulSoup(html, "html.parser")

    for element in soup([
        "script", "style", "nav", "footer",
        "aside", "noscript", "svg", "iframe",
        "form", "button"
    ]):
        element.decompose()

    selectors = [
        "article",
        "main",
        "[role='main']",
        ".article-content",
        ".post-content",
        ".entry-content",
        "#content",
        ".content",
        "body"
    ]

    best_content = ""

    for selector in selectors:
        element = soup.select_one(selector)

        if element:
            text = clean_text(
                element.get_text(separator=" ", strip=True)
            )

            if is_valid_content(text):
                return text

            if len(text) > len(best_content):
                best_content = text

    return best_content

