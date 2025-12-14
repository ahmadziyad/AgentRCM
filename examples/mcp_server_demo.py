"""Demo script for testing the FastMCP server tools."""

import asyncio
import logging

from compliance_agent.mcp.server import (
    initialize_services,
    query_compliance,
    get_recent_alerts,
    search_documents,
    analyze_policy,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def demo_query_compliance():
    """Demo the query_compliance tool."""
    print("\n" + "=" * 80)
    print("DEMO: Query Compliance Tool")
    print("=" * 80)
    
    question = "What are the requirements for title insurance underwriting?"
    print(f"\nQuestion: {question}\n")
    
    result = await query_compliance(question, max_sources=5)
    print(result)


async def demo_get_recent_alerts():
    """Demo the get_recent_alerts tool."""
    print("\n" + "=" * 80)
    print("DEMO: Get Recent Alerts Tool")
    print("=" * 80)
    
    print("\nRetrieving recent alerts...\n")
    
    result = await get_recent_alerts(limit=5)
    print(result)


async def demo_search_documents():
    """Demo the search_documents tool."""
    print("\n" + "=" * 80)
    print("DEMO: Search Documents Tool")
    print("=" * 80)
    
    query = "commercial property underwriting"
    print(f"\nSearch Query: {query}\n")
    
    result = await search_documents(query, top_k=3)
    print(result)


async def demo_analyze_policy():
    """Demo the analyze_policy tool."""
    print("\n" + "=" * 80)
    print("DEMO: Analyze Policy Tool")
    print("=" * 80)
    
    # Sample policy text
    policy_text = """
    Title Insurance Policy Guidelines
    
    This policy covers title insurance for residential properties.
    Coverage includes protection against defects in title, liens, and encumbrances.
    
    Underwriting Process:
    1. Title search must be conducted
    2. Property survey review
    3. Premium calculation based on property value
    
    Exclusions:
    - Environmental hazards
    - Zoning violations
    - Boundary disputes
    """
    
    print(f"\nAnalyzing policy ({len(policy_text)} characters)...\n")
    
    result = await analyze_policy(policy_text, max_sources=5)
    print(result)


async def main():
    """Run all demos."""
    print("\n" + "=" * 80)
    print("FastMCP Server Tools Demo")
    print("=" * 80)
    print("\nInitializing services...")
    
    # Initialize the MCP server services
    initialize_services()
    
    print("Services initialized successfully!\n")
    
    # Run demos
    try:
        await demo_query_compliance()
        await demo_get_recent_alerts()
        await demo_search_documents()
        await demo_analyze_policy()
        
    except Exception as e:
        logger.error(f"Error during demo: {e}", exc_info=True)
    
    print("\n" + "=" * 80)
    print("Demo completed!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
