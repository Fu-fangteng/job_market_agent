"""
Job Market Search MCP Server

This module exposes the JobMarketSearchSkill agent as an MCP tool so composite
agents can call it as a core capability.
"""

import os
import sys

from mcp.server.fastmcp import FastMCP

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
sys.path.append(project_root)
sys.path.append(current_dir)

from job_market_search_agent import JobMarketSearchSkill


mcp = FastMCP("job_market_search_skill")


@mcp.tool()
async def job_market_search(query: str) -> str:
    """
    Search and structure job-market postings based on natural language constraints.

    Args:
        query: Job-market search request, including optional role, location,
            time range, company type, industry, seniority, or target employers.

    Returns:
        Structured job-market search results as text.
    """
    return await JobMarketSearchSkill._mcp_tool_function(query)


if __name__ == "__main__":
    mcp.run(transport="stdio")
