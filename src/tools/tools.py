from langchain.tools import tool
import requests
from dotenv import load_dotenv
import os
from tavily import TavilyClient
from bs4 import BeautifulSoup
# import requests
import trafilatura
import pymupdf

from bs4 import BeautifulSoup
from readability import Document
from playwright.sync_api import sync_playwright
from langchain_core.tools import tool
from urllib.parse import urlparse

load_dotenv()


MAX_CHARACTERS = 5000
MIN_CONTENT_LENGTH = 300
MAX_DOWNLOAD_SIZE = 10 * 1024 * 1024

HEADERS = {
    "User-Agent": "ResearchBot/1.0",
    "Accept": "text/html,application/xhtml+xml,application/pdf,text/plain"
}


def clean_text(text: str) -> str:
    """Remove unnecessary whitespace."""

    return " ".join(text.split())


def is_valid_content(text: str) -> bool:
    """Check whether extracted content is usable."""

    if not text or len(text) < MIN_CONTENT_LENGTH:
        return False

    error_messages = [
        "please enable javascript",
        "access denied",
        "verify you are human",
        "checking your browser",
        "enable javascript to continue"
    ]

    return not any(
        message in text.lower()
        for message in error_messages
    )


# Strategy 1: Trafilatura
def scrape_trafilatura(html: str) -> str:

    content = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        include_links=False,
        favor_precision=True
    )

    return clean_text(content or "")


# Strategy 2: BeautifulSoup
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


# Strategy 3: Readability
def scrape_readability(html: str) -> str:

    document = Document(html)

    article_html = document.summary()

    soup = BeautifulSoup(article_html, "html.parser")

    return clean_text(
        soup.get_text(separator=" ", strip=True)
    )


# Strategy 4: Playwright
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


# Strategy 5: PDF extraction
def scrape_pdf(data: bytes) -> str:

    text_parts = []
    total_length = 0

    with pymupdf.open(stream=data, filetype="pdf") as document:

        for page in document:

            text = clean_text(page.get_text())

            text_parts.append(text)
            total_length += len(text)

            if total_length >= MAX_CHARACTERS:
                break

    return " ".join(text_parts)[:MAX_CHARACTERS]





@tool(description="""Search the web for recent and reliable information on a topic.
    Returns titles, URLs and relevant information.""")
def web_search(query: str) -> str:
    """Search the web for recent and reliable information on a topic.
    Returns titles, URLs and relevant information."""
    tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    results = tavily.search(query=query, max_results=5)
    output = []
    for result in results['results']:
        output.append(f"""Title: {result['title']}, url: {result['url']}, content: {result['content'][:300]} """)
    return "\n----\n".join(output)

@tool(
    description="""
    Extract readable information from a specific public webpage
    or PDF document using multiple content extraction strategies.

    Use this tool when:
    - A web search result requires deeper investigation.
    - The user provides a specific URL.
    - Detailed information is required from an article.
    - Information needs to be extracted from documentation.
    - A research paper or PDF needs to be examined.

    Input must be a complete HTTP or HTTPS URL.
    Returns a maximum of 5000 characters of extracted content.
    """
)
def scrape_webpage(url: str) -> str:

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

            content = scrape_pdf(data)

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