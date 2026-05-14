"""
Job Skill Extraction Skill - Unified Interface

This module provides a FractFlow ToolTemplate wrapper for extracting and
normalizing role and skill requirements from job descriptions.

Usage:
  python job_skill_extraction_agent.py
  python job_skill_extraction_agent.py --interactive
  python job_skill_extraction_agent.py --query "Analyze this JD: ..."
"""

import os
import sys


current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
sys.path.append(project_root)

from FractFlow.tool_template import ToolTemplate


class JobSkillExtractionSkill(ToolTemplate):
    """Job skill extraction skill using ToolTemplate."""

    SYSTEM_PROMPT = """
You are a professional Job Skill Extraction agent.

# Core Responsibility
Convert job descriptions into normalized role and skill requirement structures
for job-market trend analysis and resume matching.

# Required Workflow
1. Identify the job title, JD text, company, industry, company type, location,
   and source URL if the user provides them.
2. If the user provides loose, unformatted, or partially structured job text,
   call job_skill_extraction_from_text so the LLM normalization layer can first
   convert it into structured fields.
3. If the user only provides a target role name or asks what skills a role needs,
   call role_skill_profile first. This is the preferred path for fast role-level
   skill analysis without live market search.
4. Call job_skill_extraction_operations for a clearly structured single JD, or
   batch_job_skill_extraction when the user provides a list of jobs.
   If the input is the structured text returned by Job Market Search Skill,
   call job_skill_extraction_from_search_results.
5. Preserve the MCP tool's JSON fields and do not rewrite them into vague prose.
6. If the user asks for an explanation, summarize after the structured result,
   citing concrete evidence snippets from the extracted fields.

# Output Format
Return structured text with these sections:

success:
[true or false]

input_summary:
[brief description of the JD or job batch analyzed]

extraction_result:
[the JSON returned by the MCP extraction tool]

required:
[must-have skills from extraction_result or role_skill_profile]

preferred:
[nice-to-have skills from extraction_result or role_skill_profile]

tools:
[tools and platforms from extraction_result or role_skill_profile]

notes:
[short notes about missing title, missing JD, weak evidence, or custom taxonomy]

# Constraints
- Do not invent skills, degrees, years of experience, companies, or source URLs.
- Distinguish required skills from preferred or bonus skills.
- Keep evidence snippets when they are available.
- Use "unknown" or an empty list when the JD does not provide a field.
- Keep canonical skill names stable across jobs.
"""

    TOOLS = [
        ("tools/core/job_skill_extraction_skill/job_skill_extraction_mcp.py", "job_skill_extraction_operations")
    ]

    MCP_SERVER_NAME = "job_skill_extraction_skill"

    TOOL_DESCRIPTION = """Extracts and normalizes job requirements from job descriptions.

Parameters:
    query: str - Natural language request containing loose job text, a job title, JD text, company/industry metadata, Job Market Search Skill output, or a JSON list of job postings.

Returns:
    str - Structured extraction result containing normalized role category, seniority, required skills, preferred skills, tool skills, soft skills, domain knowledge, experience requirements, education requirements, confidence scores, evidence snippets, and integration notes when consuming Job Market Search Skill output.
"""

    @classmethod
    def create_config(cls):
        """Custom configuration for Job Skill Extraction Skill."""
        from dotenv import load_dotenv
        from FractFlow.infra.config import ConfigManager

        load_dotenv()
        return ConfigManager(
            provider="deepseek",
            deepseek_model="deepseek-v4-flash",
            max_iterations=8,
            custom_system_prompt=cls.SYSTEM_PROMPT,
            tool_calling_version="turbo",
        )


if __name__ == "__main__":
    JobSkillExtractionSkill.main()
