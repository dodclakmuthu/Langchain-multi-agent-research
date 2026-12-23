import trafilatura

from validators import clean_text

def scrape_trafilatura(html: str) -> str:

    content = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        include_links=False,
        favor_precision=True
    )

    return clean_text(content or "")
