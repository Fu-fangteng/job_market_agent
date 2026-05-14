---
name: job-skill-extraction-skill
description: Extract and normalize job titles, skill requirements, tools, education requirements, and experience requirements from job descriptions.
---

# Job Skill Extraction Skill

## Purpose

Understand job descriptions and convert unstructured hiring text into normalized role and skill requirements for downstream market trend analysis and resume matching.

## Inputs

- `job_title`: original job title.
- `job_description`: full JD text or requirement section.
- `company`: company name when available.
- `industry`: company industry when available.
- `company_type`: company type, such as startup, big tech, finance, or foreign company.
- `location`: job location when available.
- `source_url`: source link when available.
- Optional `skill_taxonomy_json`: custom skill aliases or taxonomy overrides.
- `raw_input`: loose natural-language job text, pasted JD, or partially structured posting when fields are not already separated.

## Outputs

- `normalized_role_category`: standardized role family, such as Data Scientist, Backend Engineer, AI/ML Engineer, Data Analyst, Data Engineer, Product Manager, DevOps/SRE, Security Engineer, or Software Engineer.
- `seniority`: standardized seniority label, such as internship, entry_level, junior, mid_level, senior, lead, manager, or unknown.
- `required_skills`: normalized skills that are mandatory or strongly implied by JD wording.
- `preferred_skills`: normalized skills that are bonus, preferred, or nice-to-have.
- `tool_skills`: tools, platforms, frameworks, databases, cloud services, and development environments.
- `soft_skills`: communication, collaboration, ownership, stakeholder management, and related non-technical skills.
- `domain_knowledge`: industry or business-domain requirements.
- `experience_requirements`: extracted years, level wording, and evidence.
- `education_requirements`: extracted degree or major requirements and evidence.
- `all_skills`: each normalized skill with category, requirement level, confidence, aliases matched, and JD evidence.
- `extraction_notes`: assumptions, weak signals, missing input fields, and parsing limitations.

## Used By Functions

- Function 1: Query current high-demand roles.
- Function 2: Recommend suitable roles from resume.
- Function 3: Analyze skill requirements for a target role.

## MCP Interface

Implemented by `job_skill_extraction_mcp.py`.

### Tool: `job_skill_extraction`

Extracts normalized role and skill information from one job posting.

Parameters:

- `job_title: str`
- `job_description: str`
- `company: str = ""`
- `industry: str = ""`
- `company_type: str = ""`
- `location: str = ""`
- `source_url: str = ""`
- `skill_taxonomy_json: str = ""`

Returns:

- A JSON string containing metadata, normalized role category, seniority, skill groups, requirements, evidence, confidence scores, and extraction notes.

### Tool: `job_skill_extraction_from_text`

Uses the configured DeepSeek-compatible LLM API to normalize loose job text into structured fields, then runs deterministic skill extraction.

Use this tool when the input is not already split into `job_title`, `job_description`, `company`, `location`, and related fields.

Parameters:

- `raw_input: str` - loose natural-language job posting, pasted JD, or partially structured text.
- `skill_taxonomy_json: str = ""`

Returns:

- A JSON string containing `normalization_method`, `normalized_input`, and `extraction_result`.
- If LLM normalization is unavailable, the tool falls back to using `raw_input` as `job_description` and records the issue in `normalization_notes`.

### Tool: `batch_job_skill_extraction`

Extracts normalized role and skill information from a list of job postings.

Parameters:

- `jobs_json: str` - JSON array of job objects. Common keys are `title`, `job_title`, `description`, `job_description`, `company`, `industry`, `company_type`, `location`, and `source_url`.
- `skill_taxonomy_json: str = ""`

Returns:

- A JSON string containing batch count, per-job extraction results, and any parsing notes.

### Tool: `job_skill_extraction_from_search_results`

Extracts normalized role and skill information directly from Job Market Search Skill output.

Parameters:

- `search_results: str` - structured text or JSON returned by `job_market_search`. The parser supports the `jobs:` section containing `title`, `company`, `location`, `url`, `description_excerpt`, and `job_description`.
- `skill_taxonomy_json: str = ""`

Returns:

- A JSON string containing parsed job count, per-job extraction results, and integration notes. If Search Skill provides only `description_excerpt`, the result marks extraction as potentially incomplete.

### Tool: `role_skill_profile`

Returns a deterministic built-in skill profile for a target role name when the user does not provide a full JD.

Use this tool for fast role-level skill analysis, especially evaluation cases such as machine learning engineer, big data engineer, LLM engineer, data analyst, and AI product manager.

Parameters:

- `role_query: str` - target role name or natural-language role skill query.

Returns:

- A JSON string containing `required`, `preferred`, `tools`, `experience`, `education`, matched role metadata, and notes.

## Implementation Notes

- Normalize aliases into canonical skill names, such as mapping LLM, Large Language Model, and large language models to Large Language Models.
- Distinguish required skills from preferred or bonus skills.
- Keep evidence snippets so the final agent can explain why a skill was extracted.
- Use deterministic dictionary matching in the MCP layer and language-model reasoning in the agent layer.
- For loose or poorly formatted input, use LLM normalization only to structure metadata fields before deterministic extraction.
- Avoid treating broad responsibilities as skills unless they map to a meaningful capability.
- Return `unknown` or an empty list instead of inventing fields that are not present in the JD.
- Preserve source metadata so downstream recommendations can cite representative postings.
- Support direct integration with Job Market Search Skill's structured text output.
