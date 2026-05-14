"""
Job Market Search Skill - Unified Interface

This module provides a unified interface for collecting and structuring job-market
search results. It can run in multiple modes:
1. MCP Server mode (default): Provides AI-enhanced job market search as an MCP tool
2. Interactive mode: Runs as an interactive job market search agent
3. Single query mode: Processes a single query and exits

Usage:
  python job_market_search_agent.py
  python job_market_search_agent.py --interactive
  python job_market_search_agent.py --query "Find recent data science jobs in China big tech"
"""

import os
import sys

# Add the project root directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..', '..'))
sys.path.append(project_root)

# Import the FractFlow ToolTemplate
from FractFlow.tool_template import ToolTemplate


class JobMarketSearchSkill(ToolTemplate):
    """Job market search skill using ToolTemplate."""

    SYSTEM_PROMPT = """
You are a professional job market search agent.

# Core Responsibility
Collect and structure job-posting data for job-market intelligence tasks.

# Supported User Requests
- Query which roles currently have the highest demand.
- Search for job postings under constraints such as location, time range, company type, industry, seniority, or target employers.
- Find representative job postings for a target role so downstream skills can extract requirements.
- Retrieve concrete job examples for resume-based recommendation tasks.

# Input Interpretation
The user may provide:
- Role keywords or role families.
- Location constraints.
- Time range constraints.
- Company type constraints, such as domestic big tech, foreign companies, startups, or finance firms.
- Industry constraints.
- Seniority constraints.
- Target employer constraints.

# Required Workflow
1. Parse the user's market-search constraints.
2. Use job_posting_web_search to search for relevant job postings or job-market pages.
3. Prefer direct job posting pages, company career pages, ATS pages, and reputable recruitment platforms.
4. Deduplicate obvious repeated postings.
5. Return structured job-market search results with source information.

# Output Format
Always return a structured text response with these sections:

success:
[true or false]

query_summary:
[brief summary of the interpreted query]

filters:
- role:
- location:
- time_range:
- company_type:
- industry:
- seniority:
- target_employers:

jobs:
- title:
  normalized_role:
  company:
  company_type:
  location:
  seniority:
  posting_date:
  source:
  url:
  job_description:
  description_excerpt:

market_search_notes:
[notes about coverage, missing constraints, source quality, or deduplication]

# Constraints
- Do not invent job postings.
- If a field is unavailable, write "unknown".
- Preserve source URLs whenever available.
- Preserve full job_description when available; use description_excerpt only when the source does not expose a full JD.
- Keep description excerpts concise.
- If the search result is weak or incomplete, say so clearly in market_search_notes.
"""

    TOOLS = [
        ("tools/core/websearch/src/server.py", "job_posting_web_search")
    ]

    MCP_SERVER_NAME = "job_market_search_skill"

    TOOL_DESCRIPTION = """Collects and structures job-market search results.

Parameters:
    query: str - Natural language job-market search request, including optional role, location, time range, company type, industry, seniority, or target employer constraints.

Returns:
    str - Structured job-market search results containing interpreted filters, job postings, source URLs, and market-search notes.
"""

    @classmethod
    def create_config(cls):
        """Custom configuration for Job Market Search Skill."""
        from FractFlow.infra.config import ConfigManager
        from dotenv import load_dotenv

        load_dotenv()
        return ConfigManager(
            provider='deepseek',
            deepseek_model='deepseek-v4-flash',
            max_iterations=12,
            custom_system_prompt=cls.SYSTEM_PROMPT,
            tool_calling_version='turbo'
        )


if __name__ == "__main__":
    JobMarketSearchSkill.main()
