# Job Market Intelligence Agent

## Supported Functions

This composite agent supports three user-facing functions:

1. Query which job roles currently have the highest market demand.
2. Recommend suitable job roles from a resume or self-description, with optional constraints such as region, company type, industry, seniority, or target employers.
3. Analyze a target job role and summarize the skills, tools, experience, and education requirements commonly expected for that role.

## Composite Agent Role

The Job Market Intelligence Agent is responsible for coordinating four core skills to transform market data and candidate information into job-market insights and personalized recommendations. It does not own low-level data collection, extraction, trend calculation, or resume matching directly. Instead, it routes each user request to the relevant skills, merges their outputs, and returns a clear final answer.

## Overall Input

- User intent: demand query, resume-based recommendation, or target-role skill analysis.
- Query constraints: location, time range, company type, industry, seniority, role family, or target employers.
- Resume or self-description when the user asks for job recommendations.
- Target role name when the user asks what skills a role requires.

## Overall Output

- For job-demand queries: role demand ranking, growth signals, representative companies, and core skill summaries.
- For resume-based recommendations: recommended roles, match scores, matched skills, missing skills, recommendation reasons, and improvement suggestions.
- For target-role analysis: required skills, preferred skills, common tools, experience requirements, education requirements, and learning priorities.

## Function-to-Skill Mapping

### Function 1: Query Current High-Demand Roles

Used skills:

- Job Market Search Skill: collects and filters job postings based on the user's market constraints.
- Job Skill Extraction Skill: normalizes job titles and extracts skill requirements from job descriptions.
- Market Trend Analysis Skill: ranks roles by demand volume and identifies growth trends.

Final output:

- High-demand role ranking.
- Demand trend summary.
- Representative companies or job examples.
- Core skills associated with each role.

### Function 2: Recommend Suitable Roles From Resume

Used skills:

- Resume Matching Recommendation Skill: parses the resume or self-description and builds a candidate profile.
- Job Skill Extraction Skill: provides normalized role-skill profiles for comparison.
- Market Trend Analysis Skill: provides demand and growth signals for default recommendation ranking.
- Job Market Search Skill: retrieves concrete job examples when constraints require specific companies, regions, or industries.

Final output:

- Recommended roles.
- Match scores and explanation.
- Existing strengths.
- Skill gaps.
- Suggested next learning or resume-improvement actions.

### Function 3: Analyze Skill Requirements for a Target Role

Used skills:

- Job Market Search Skill: finds relevant job postings for the target role.
- Job Skill Extraction Skill: extracts required skills, preferred skills, tools, education, and experience requirements.
- Market Trend Analysis Skill: aggregates high-frequency skills and identifies trending skills for that role.

Final output:

- Required skills.
- Preferred or bonus skills.
- Common tools and platforms.
- Experience and education expectations.
- Skill priority list for preparation.

## Core Skills

1. Job Market Search Skill
2. Job Skill Extraction Skill
3. Market Trend Analysis Skill
4. Resume Matching Recommendation Skill

