---
name: market-trend-analysis-skill
description: Analyze structured job and skill data to identify high-demand roles, trending skills, skill clusters, and market demand changes over time.
---

# Market Trend Analysis Skill

## Purpose

Analyze job-market demand and skill trends from structured job postings and extracted skill data.

## Inputs

- Structured job postings.
- Job-to-skill mappings.
- Posting dates.
- Normalized role categories.
- Location, industry, company type, and seniority filters.
- Time range.
- Optional market reports or web search context.

## Outputs

- Role demand ranking.
- Role growth trend.
- Skill frequency ranking.
- Skill growth trend.
- High-demand skill list.
- Fast-growing skill list.
- Skill co-occurrence relationships.
- Skill clusters.
- Representative jobs or companies for each trend.
- Data quality notes, sample size, and time span.

## Used By Functions

- Function 1: Query current high-demand roles.
- Function 2: Recommend suitable roles from resume.
- Function 3: Analyze skill requirements for a target role.

## MCP Interface

Implemented by `market_trend_analysis_mcp.py`.

### Tool: `market_trend_analysis`

Analyzes structured job postings, skill extraction results, or a natural-language trend question.

Parameters:

- `query: str` - trend analysis request, optionally including job postings, skill mappings, filters, and time range.

Returns:

- A structured text report containing role demand ranking, skill frequency ranking, fast-growing skills, co-occurrence pairs, skill clusters, and trend caveats.

## Implementation Notes

- Separate current demand volume from growth rate.
- Use posting date to calculate trends over time when the data supports it.
- Support filters such as region, company type, industry, and seniority.
- Build skill co-occurrence signals from jobs where multiple skills appear together.
- Report sample size and time range so trend claims are interpretable.
- If sample size is small or time data is missing, explicitly mark the analysis as limited.
