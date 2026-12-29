import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from src.tools.tools import web_search,scrape_webpage
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

llm = ChatOpenAI( model="gpt-4o-mini",
    # reasoning_effort="none",
    temperature=0,
    api_key=OPENAI_API_KEY)

# search agent
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search]
    )
    
def build_scrape_agent():
    return create_agent(
        model=llm,
        tools=[scrape_webpage]
    )
    
    
writer_prompt = ChatPromptTemplate.from_message([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports"),
    ("humen", """Write a detailed research report on the topic below
     Topic: {topic}
     
     Research gathered:
     {research}
     
     Structure the report as:
        - Introduction
        - Key Findings (minimum 3 well explained points)
        - Conclusion
        - Sources (list all urls found in the research)
        
    be detailed factual and professional
     
     """)
])

writer_chain = writer_prompt | llm | StrOutputParser()

# critic chain
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a sharp and constructive research critic, Be honest and specific"),
    ("humen", """
        Review the research report below and evaluate it strictly.
        
        Report:
        {report}
        
        Respond in this exact format
        Score: x/10
        
        Strength
        - ...
        - ...
        
        Areas to improve:
        - ...
        - ...
        
        One line verdict:
        ...
     
     """)
])
critic_chain = critic_prompt | llm | StrOutputParser()