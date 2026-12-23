from langchain.tools import tool

from dotenv import load_dotenv
import os
from tavily import TavilyClient
from langchain_core.tools import tool
from services.scraper.scraper_service import scrape


load_dotenv()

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
    return scrape(url)