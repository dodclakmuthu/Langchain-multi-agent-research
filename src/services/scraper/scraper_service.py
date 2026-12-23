import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from validators import clean_text, is_valid_content
from stratagies.pdf_strategy import scrape_pdf
from stratagies.beautifulsoup_strategy import scrape_beautifulsoup
from stratagies.trafilatura_strategy import scrape_trafilatura
from stratagies.playwright_strategy import scrape_playwright
from stratagies.readability_strategy import scrape_readability

MAX_DOWNLOAD_SIZE = 10 * 1024 * 1024
MAX_CHARACTERS = 5000
MIN_CONTENT_LENGTH = 300

HEADERS = {
    "User-Agent": "ResearchBot/1.0",
    "Accept": "text/html,application/xhtml+xml,application/pdf,text/plain"
}


def scrape(url: str):
    try:
        parsed_url = urlparse(url)

        if parsed_url.scheme not in ("http", "https") or not parsed_url.hostname:
            return "Error: Invalid URL."

        # Download content once
        with requests.get(
            url,
            headers=HEADERS,
            timeout=(5, 15),
            stream=True
        ) as response:

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            data = bytearray()

            for chunk in response.iter_content(chunk_size=8192):

                if len(data) + len(chunk) > MAX_DOWNLOAD_SIZE:
                    return "Error: Download exceeds 10 MB."

                data.extend(chunk)

            data = bytes(data)

        # Handle PDF documents
        if "application/pdf" in content_type or data.startswith(b"%PDF"):

            content = scrape_pdf(data, MAX_CHARACTERS)

            return content or "Error: No readable PDF text found."

        # Handle plain text
        if "text/plain" in content_type:

            return clean_text(
                data.decode("utf-8", errors="replace")
            )[:MAX_CHARACTERS]

        # Reject unsupported file formats
        if content_type and not any(
            item in content_type
            for item in ["text/html", "application/xhtml+xml"]
        ):
            return "Error: Unsupported content type."

        # Detect HTML encoding
        html = str(BeautifulSoup(data, "html.parser"))

        strategies = [
            scrape_trafilatura,
            scrape_beautifulsoup,
            scrape_readability
        ]

        best_content = ""

        # Try static extraction strategies
        for strategy in strategies:

            try:
                content = strategy(html)

                if is_valid_content(content):
                    return content[:MAX_CHARACTERS]

                if len(content) > len(best_content):
                    best_content = content

            except Exception:
                continue

        # Fall back to browser rendering
        try:
            content = scrape_playwright(url)

            if is_valid_content(content):
                return content[:MAX_CHARACTERS]

            if len(content) > len(best_content):
                best_content = content

        except Exception:
            pass

        # Preserve genuinely short pages
        if best_content and len(best_content) < MIN_CONTENT_LENGTH:
            return best_content[:MAX_CHARACTERS]

        return "Error: Unable to extract readable content."

    except requests.exceptions.Timeout:
        return "Error: Request timed out."

    except requests.exceptions.HTTPError as e:
        return f"Error: HTTP {e.response.status_code}"

    except requests.exceptions.RequestException as e:
        return f"Error: Request failed: {e}"[:MAX_CHARACTERS]

    except Exception as e:
        return f"Error: Content extraction failed: {e}"[:MAX_CHARACTERS]