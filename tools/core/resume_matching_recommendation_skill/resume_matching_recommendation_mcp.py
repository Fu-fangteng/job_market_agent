"""
Resume Matching Recommendation MCP Server

This module exposes the ResumeMatchingRecommendationSkill agent as an MCP tool
so composite agents can call it as a core resume recommendation capability.
"""

import os
import sys

from mcp.server.fastmcp import FastMCP

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
sys.path.append(project_root)
sys.path.append(current_dir)

from resume_matching_recommendation_agent import ResumeMatchingRecommendationSkill


mcp = FastMCP("resume_matching_recommendation_skill")


@mcp.tool()
async def resume_matching_recommendation(query: str) -> str:
    """
    Recommend suitable roles or jobs from a resume or candidate self-description.

    Args:
        query: Resume text, self-description, candidate background, target
            preferences, and optional role profiles, job descriptions, market
            trend signals, or job examples.

    Returns:
        Structured recommendation results as text, including candidate profile,
        match scores, matched skills, missing skills, recommendation reasons,
        learning priorities, and resume improvement suggestions.
    """
    return await ResumeMatchingRecommendationSkill._mcp_tool_function(query)


if __name__ == "__main__":
    mcp.run(transport="stdio")
