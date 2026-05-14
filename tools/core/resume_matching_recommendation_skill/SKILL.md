---
name: resume-matching-recommendation-skill
description: Parse a resume or self-description, compare the candidate profile with market role requirements, and recommend suitable jobs with skill gaps and reasons.
---

# Resume Matching Recommendation Skill

## Purpose

Recommend suitable job roles and job opportunities by comparing a student's resume or self-description against market demand and role skill requirements.

## Inputs

- Resume text, uploaded resume content, or self-description.
- Candidate education background.
- Candidate projects.
- Candidate internships or work experience.
- Candidate skills.
- Target preferences, such as location, company type, industry, seniority, salary, or remote preference.
- Market role profiles from job-skill extraction.
- Market demand and trend signals from market trend analysis.

## Outputs

- Candidate profile.
- Extracted candidate skills.
- Recommended role list.
- Recommended job examples when available.
- Match score for each role or job.
- Matched skills.
- Missing required skills.
- Missing preferred skills.
- Recommendation reason.
- Role category: current match, growth match, or long-term target.
- Learning priorities.
- Resume improvement suggestions.

## Used By Functions

- Function 2: Recommend suitable roles from resume.

## Implementation Notes

- Give more weight to skills demonstrated in projects or internships than skills only listed in a skill section.
- If the user gives constraints, rank only within those constraints.
- If the user gives no constraints, rank by skill match, market demand, growth potential, and student friendliness.
- Explain every recommendation with concrete matched evidence and missing requirements.
- Do not over-recommend senior roles when the candidate profile is clearly entry-level.

