"""
Market Trend Analysis MCP Server

Exposes the MarketTrendAnalysisSkill agent as an MCP tool so composite
agents can call it as a core capability.
"""

import os
import sys

from mcp.server.fastmcp import FastMCP

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
sys.path.append(project_root)
sys.path.append(current_dir)

from market_trend_analysis_agent import MarketTrendAnalysisSkill


mcp = FastMCP("market_trend_analysis_skill")


@mcp.tool()
async def market_trend_analysis(query: str) -> str:
    """
    Analyze job-market trends from structured job postings and skill data.

    Args:
        query: Trend analysis request. May include structured job posting data,
            extracted skill mappings, or natural language constraints such as
            region, time range, company type, industry, or seniority.

    Returns:
        Structured market trend analysis as text.
    """
    return await MarketTrendAnalysisSkill._mcp_tool_function(query)


if __name__ == "__main__":
    mcp.run(transport="stdio")
