from bs4 import BeautifulSoup
from readability import Document
from validators import clean_text

def scrape_readability(html: str) -> str:

    document = Document(html)

    article_html = document.summary()

    soup = BeautifulSoup(article_html, "html.parser")

    return clean_text(
        soup.get_text(separator=" ", strip=True)
    )
