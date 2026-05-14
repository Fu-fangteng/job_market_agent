---
name: job-market-search-skill
description: Collect and filter job-market data for demand queries, resume-based recommendations, and target-role skill analysis.
---

# Job Market Search Skill

## Purpose

Collect, filter, and structure job-posting data from recruitment platforms, company career pages, ATS systems, and professional networks.

## Inputs

- Role keyword or role family, such as data scientist, backend engineer, AI product manager, or algorithm engineer.
- Location constraints, such as China, United States, Beijing, Shanghai, remote, or no location limit.
- Time range, such as current market, last 30 days, last 3 months, or a specific year.
- Company constraints, such as domestic big tech, foreign companies, startups, finance firms, or specific target employers.
- Industry constraints.
- Seniority constraints, such as internship, new graduate, junior, mid-level, or senior.
- Optional source constraints, such as selected job boards or company career pages.

## Outputs

- Structured job list.
- Job title.
- Normalized role keyword.
- Company name.
- Company type tag.
- Location.
- Seniority level.
- Posting date.
- Job description text.
- Source URL.
- Data source name.
- Collection timestamp.
- Deduplication identifier.

## Used By Functions

- Function 1: Query current high-demand roles.
- Function 2: Recommend suitable roles from resume.
- Function 3: Analyze skill requirements for a target role.

## Implementation Notes

- Prefer official APIs and public ATS endpoints when available.
- Preserve source URL and timestamp for explainability.
- Deduplicate jobs by company, title, location, and description similarity.
- Tag company type when the user specifies constraints such as domestic big tech, foreign company, or startup.
- Return structured data even when the source content is messy.

