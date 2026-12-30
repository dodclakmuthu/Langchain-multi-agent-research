from src.agents.agents import build_search_agent, build_scrape_agent, writer_chain, critic_chain

def run_research_chain(topic: str) -> dict:
    state = {}
    
    # search agent working
    print("\n"+"="*50)
    print("step1 - search agent is working")
    print("="*50)
    
    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "message": [("user", f"find recent, reliable and detailed information about: {topic}")]
    })
    state["search_result"] = search_result['messages'][-1].content
    
    print("\n search result ", state['search_result'])