# FractFlow — Evaluation Framework Guide

> **Audience:** This document is written for collaborators joining the project. It covers every file in the `evaluation/` directory, the APIs and interfaces the evaluation system relies on, how to run evaluations end-to-end, and what work remains before final integration.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [APIs & External Interfaces](#3-apis--external-interfaces)
4. [Directory Structure](#4-directory-structure)
5. [File-by-File Reference](#5-file-by-file-reference)
   - [run_eval.py](#51-run_evalpy--evaluation-cli-entry-point)
   - [llm_judge.py](#52-llm_judgepy--llm-as-judge-scorer)
   - [metrics.py](#53-metricspy--rule-based-metric-helpers)
   - [evaluators/base_evaluator.py](#54-evaluatorsbase_evaluatorpy--abstract-base-class)
   - [evaluators/demand_evaluator.py](#55-evaluatorsdemand_evaluatorpy--f1)
   - [evaluators/resume_evaluator.py](#56-evaluatorsresume_evaluatorpy--f2)
   - [evaluators/skill_evaluator.py](#57-evaluatorsskill_evaluatorpy--f3)
   - [test_cases/](#58-test_cases--test-inputs)
   - [results/](#59-results--output-json)
   - [html_exporter.py](#510-html_exporterpy--report-generator)
   - [template.html / report.html](#511-templatehtml--reporthtml--visual-report)
6. [Scoring Design](#6-scoring-design)
7. [How to Run an Evaluation](#7-how-to-run-an-evaluation)
8. [Current Status & What's Missing](#8-current-status--whats-missing)
9. [Collaborator Handoff: Implementing Skills (F3)](#9-collaborator-handoff-implementing-skills-f3)
10. [Collaborator Handoff: Final Integration](#10-collaborator-handoff-final-integration)
11. [Adding a New Evaluator](#11-adding-a-new-evaluator)
12. [Environment Setup](#12-environment-setup)

---

## 1. System Overview

The evaluation framework measures the quality of three core agent functions (F1, F2, F3) in the **Job Market Intelligence** system built on the FractFlow agent framework.

| Function | Name | What it does |
|---|---|---|
| **F1** | Demand Query | Given a natural-language query (city + industry + time range), rank job roles by market demand and surface skill frequency trends |
| **F2** | Resume Match | Given a resume, recommend the best-fit job roles, identify skill gaps, and explain the reasoning |
| **F3** | Skill Analysis | Given a target role name, extract and classify its required vs. preferred skills from market JD data |

Each function is evaluated across **5 test cases**. Scores are on a **1.0 – 5.0 scale**. The overall system score is the unweighted average of F1 + F2 + F3 averages.

---

## 2. Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    run_eval.py (CLI)                     │
│   --function [all|f1|f2|f3]  --cases N  --case-id ID    │
└──────────┬──────────────┬────────────────┬──────────────┘
           │              │                │
           ▼              ▼                ▼
  DemandEvaluator  ResumeEvaluator   SkillEvaluator
  (F1)             (F2)              (F3)
           │              │                │
           └──────────────┴────────────────┘
                          │
                          ▼
              BaseEvaluator.run(test_case)
                          │
          ┌───────────────┴────────────────┐
          │                                │
          ▼                                ▼
  agent._mcp_tool_function(query)    score(output, case)
  [FractFlow ToolTemplate]                 │
          │                    ┌───────────┴───────────┐
          │                    │                       │
          ▼                    ▼                       ▼
    Agent Output       metrics.py               llm_judge.py
    (plain text)    (rule-based checks)    (DeepSeek API judge)
                               │                       │
                               └───────────┬───────────┘
                                           │
                                           ▼
                              scores dict per test case
                                           │
                                           ▼
                            results/eval_<timestamp>.json
                                           │
                                           ▼
                              html_exporter.py
                                           │
                                           ▼
                              evaluation/report.html
```

---

## 3. APIs & External Interfaces

### 3.1 DeepSeek API (LLM-as-Judge)

The evaluation system uses **DeepSeek** (`deepseek-chat`) as the LLM judge to score qualitative metrics. It is accessed via an **OpenAI-compatible client**:

```python
from openai import OpenAI

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)
```

**Required environment variable:**
```
DEEPSEEK_API_KEY=sk-...
```

The judge is called with `temperature=0.1` and `max_tokens=200`, and is expected to return strict JSON:
```json
{"score": 4.2, "reason": "One concise sentence."}
```

> **Why DeepSeek instead of OpenAI?** Cost efficiency. DeepSeek's API is OpenAI-compatible, so swapping to GPT-4o only requires changing `base_url` and `api_key`.

### 3.2 FractFlow Agent Interface (`ToolTemplate`)

Each evaluator calls the agent under test through FractFlow's `ToolTemplate` abstract class. The interface is:

```python
output: str = await AgentClass._mcp_tool_function(query: str)
```

- `AgentClass` is a subclass of `ToolTemplate` (defined in `FractFlow/tool_template.py`)
- `_mcp_tool_function` is an **async** class method
- It returns a plain-text string — the agent's response
- The evaluator stores the first 400 characters as `output_preview` in the results JSON

**Agent classes currently wired up via `evaluation/agent_interface.py`:**

| Function | Agent Class | Import Path |
|---|---|---|
| F1 | `MarketTrendAnalysisSkill` | `tools.core.market_trend_analysis_skill.market_trend_analysis_agent` |
| F2 | `ResumeMatchingRecommendationSkill` | `tools.core.resume_matching_recommendation_skill.resume_matching_recommendation_agent` |
| F3 | `JobSkillExtractionSkill` | `tools.core.job_skill_extraction_skill.job_skill_extraction_agent` |

The mapping is centralized in `evaluation/agent_interface.py`. F1 uses the trend skill directly for stable evaluation; the production composite agent still coordinates search + extraction + trend analysis for user-facing demand queries. If a future version changes which agent owns a function, update `evaluation/agent_interface.py` instead of editing each evaluator.

---

## 4. Directory Structure

```
evaluation/
│
├── EVAL_GUIDE.md               ← This file
├── run_eval.py                 ← CLI entry point: runs all evaluators
├── agent_interface.py          ← F1/F2/F3 agent-class bindings
├── llm_judge.py                ← DeepSeek-powered LLM judge
├── metrics.py                  ← Rule-based metric helpers
│
├── evaluators/
│   ├── __init__.py
│   ├── base_evaluator.py       ← Abstract base class for all evaluators
│   ├── demand_evaluator.py     ← F1: Demand Query evaluator
│   ├── resume_evaluator.py     ← F2: Resume Match evaluator
│   └── skill_evaluator.py      ← F3: Skill Analysis evaluator
│
├── test_cases/
│   ├── demand_queries.json     ← 5 F1 test cases
│   ├── resumes.json            ← 5 F2 test cases (with resume_text)
│   └── skill_queries.json      ← 5 F3 test cases (with expected skills)
│
├── results/
│   └── eval_<timestamp>.json   ← Auto-saved result per run
│
├── html_exporter.py            ← Reads results JSON → writes report.html
├── template.html               ← Base HTML template (no real data)
└── report.html                 ← Final visual report (generated)
```

---

## 5. File-by-File Reference

### 5.1 `run_eval.py` — Evaluation CLI Entry Point

**Purpose:** Orchestrates the full evaluation pipeline. Loads test cases, runs each evaluator, computes system-level metrics, saves results as JSON, and prints a summary table.

**Usage:**
```bash
# Run all three functions
python evaluation/run_eval.py --function all

# Run only F1
python evaluation/run_eval.py --function f1

# Run F2 with only the first 2 cases
python evaluation/run_eval.py --function f2 --cases 2

# Run a single test case by ID
python evaluation/run_eval.py --function f3 --case-id f3_001
```

**Key arguments:**

| Argument | Type | Default | Description |
|---|---|---|---|
| `--function` | `all\|f1\|f2\|f3` | `all` | Which function(s) to evaluate |
| `--cases` | `int` | `None` (all) | Limit test cases per function |
| `--case-id` | `str` | `None` | Run only a single case by its JSON `id` field |

**Output:**
- Prints per-case score + latency to stdout
- Prints a summary table at the end
- Saves `results/eval_<YYYY-MM-DD_HHMMSS>.json`

**System-level metrics computed:**
- `overall_score` — unweighted mean of F1/F2/F3 averages
- `tool_call_success_rate_pct` — fraction of cases that completed without an exception
- `avg_latency_s` — mean end-to-end latency across all cases
- `total_wall_time_s` — wall-clock time for the entire run

---

### 5.2 `llm_judge.py` — LLM-as-Judge Scorer

**Purpose:** Wraps the DeepSeek API and provides two functions for scoring qualitative metrics.

**Functions:**

```python
def judge(criterion: str, context: str, output: str, max_retries: int = 2) -> dict:
    """
    Score one criterion for one output.
    Returns: {"score": float (1.0–5.0), "reason": str}
    """
```

```python
def judge_batch(criteria_map: dict, context: str, output: str) -> dict:
    """
    Score multiple criteria for one output.
    criteria_map = {"metric_name": "criterion description text", ...}
    Returns: {"metric_name": {"score": float, "reason": str}, ...}
    """
```

**How it works internally:**
1. Sends a system prompt defining the 1–5 scoring rubric
2. Sends a user message containing: criterion description + original query context + agent output
3. Parses the JSON response; retries up to `max_retries` times on parse failure
4. Falls back to `score: 3.0` if all retries fail

**Model parameters:**
- Model: `deepseek-chat`
- Temperature: `0.1` (low, for reproducibility)
- Max tokens: `200` (score + one-sentence reason is sufficient)

> **To switch to GPT-4o:** Change `base_url` to `https://api.openai.com/v1`, change `api_key` to your `OPENAI_API_KEY`, and change `model` to `"gpt-4o"`.

---

### 5.3 `metrics.py` — Rule-Based Metric Helpers

**Purpose:** Deterministic (non-LLM) checks that don't require API calls. Faster and cheaper than LLM judging; used as a complement.

**Functions:**

| Function | What it checks | Returns |
|---|---|---|
| `check_structure_completeness(output, required_sections)` | Whether each required keyword/section appears in the output | 1.0–5.0 (linear from 0%–100% coverage) |
| `check_recommendation_diversity(output, min_distinct)` | Whether the output mentions ≥ N distinct role categories | 5.0 / 4.0 / 2.5 / 1.5 |
| `compute_tool_call_success_rate(total, failed)` | Percentage of successful tool calls | 0.0–100.0 |
| `compute_overall_score(f1, f2, f3)` | Equal-weight average | float |
| `score_to_grade(score)` | Converts 1–5 score to A/B/C/D letter | str |

**Required section keywords per function:**

```python
F1_REQUIRED_SECTIONS = [
    "success:", "analysis_summary:", "role_demand_ranking:",
    "skill_frequency_ranking:", "trend_notes:",
]

F2_REQUIRED_SECTIONS = [
    "recommended_roles", "match_score", "matched_skills", "missing", "reason",
]

F3_REQUIRED_SECTIONS = [
    "required", "preferred", "tools",
]
```

> These keywords define the **expected output schema** for each function. If your agent's output format differs, update these lists to match.

---

### 5.4 `evaluators/base_evaluator.py` — Abstract Base Class

**Purpose:** Shared scaffolding for all three evaluators. Handles the agent call, latency measurement, error handling, and result accumulation.

**Abstract methods subclasses must implement:**

```python
def score(self, output: str, test_case: dict) -> dict:
    """Score the agent output. Return {metric_name: value_or_dict}."""

def _get_agent_class(self):
    """Return the ToolTemplate subclass to invoke."""
```

**`run(test_case)` does the following:**
1. Extracts `test_case["query"]`
2. Calls `AgentClass._mcp_tool_function(query)` inside a `try/except`
3. Records latency
4. Calls `self.score(output, test_case)` if successful
5. Appends a structured `result` dict to `self._results`

**Result dict schema per test case:**
```json
{
  "id": "f1_001",
  "function": "f1_demand_query",
  "query": "...",
  "success": true,
  "latency_s": 8.2,
  "output_preview": "first 400 chars of agent output",
  "scores": {
    "structure_completeness": 4.6,
    "filter_adherence": {"score": 4.3, "reason": "..."},
    "content_quality":  {"score": 4.1, "reason": "..."},
    "f1_avg": 4.33
  },
  "error": ""
}
```

---

### 5.5 `evaluators/demand_evaluator.py` — F1

**Purpose:** Evaluates Function 1 (market demand query).

**Agent called:** `MarketTrendAnalysisSkill`

**Metrics:**

| Metric | Type | Description |
|---|---|---|
| `structure_completeness` | Rule-based | Checks for 5 required output sections |
| `filter_adherence` | LLM judge | Did the output correctly apply location/time/industry filters? |
| `content_quality` | LLM judge | Is the role ranking plausible, well-supported, and data-rich? |
| `f1_avg` | Computed | Mean of the three above |

---

### 5.6 `evaluators/resume_evaluator.py` — F2

**Purpose:** Evaluates Function 2 (resume-based job recommendation).

**Agent called:** `ResumeMatchingRecommendationSkill`

**Input preparation:** The evaluator prepends the resume text to the query before passing to the agent:
```python
full_query = f"{case['query']}\n\nResume:\n{case['resume_text']}"
```

**Metrics:**

| Metric | Type | Description |
|---|---|---|
| `recommendation_diversity` | Rule-based | Does the output mention ≥ 2 distinct role categories? |
| `role_match_score` | LLM judge | Do recommended roles genuinely fit the candidate's background? |
| `skill_gap_accuracy` | LLM judge | Are the identified skill gaps specific, accurate, and actionable? |
| `f2_avg` | Computed | Mean of the three above |

---

### 5.7 `evaluators/skill_evaluator.py` — F3

**Purpose:** Evaluates Function 3 (skill requirement analysis for a target role).

**Agent called:** `JobSkillExtractionSkill`

**Input enrichment:** If `expected_required` or `expected_preferred` are present in the test case, they are appended to the LLM judge context as a reference ground truth.

**Metrics:**

| Metric | Type | Description |
|---|---|---|
| `structure_completeness` | Rule-based | Checks for `required`, `preferred`, `tools` sections in output |
| `skill_coverage` | LLM judge | Does the output capture the core industry-standard skills for this role? |
| `required_preferred_distinction` | LLM judge | Is the required / preferred split sensible and actionable? |
| `content_quality` | LLM judge | Overall depth: tools, experience requirements, education, trends |
| `f3_avg` | Computed | Mean of the three LLM judge scores (structure is tracked but excluded) |

---

### 5.8 `test_cases/` — Test Inputs

Three JSON files, one per function. Each is a list of test case objects.

#### `demand_queries.json` (F1)
```json
{
  "id": "f1_001",
  "query": "最近3个月北京互联网大厂数据分析岗需求趋势",
  "expected_filters": { "location": "北京", "time_range": "3个月", "company_type": "大厂" },
  "expected_sections": ["role_demand_ranking", "skill_frequency_ranking", "fast_growing_skills"]
}
```
`expected_filters` and `expected_sections` are **metadata for human reference** — the LLM judge uses the query text directly; these fields are not programmatically enforced.

#### `resumes.json` (F2)
```json
{
  "id": "f2_001",
  "query": "根据我的简历推荐合适的岗位",
  "label": "Statistics background, 1y exp",
  "resume_text": "Education: B.S. Statistics ...\nSkills: Python, SQL, ..."
}
```
`resume_text` is the full resume content injected into the query by `ResumeEvaluator`.

#### `skill_queries.json` (F3)
```json
{
  "id": "f3_001",
  "query": "机器学习工程师所需技能分析",
  "expected_required": ["Python", "PyTorch", "SQL", "统计学"],
  "expected_preferred": ["Docker", "MLOps", "Spark"],
  "expected_tools": ["PyTorch", "sklearn", "Git"]
}
```
`expected_required` / `expected_preferred` / `expected_tools` are ground-truth references injected into the LLM judge's context.

**To add more test cases:** append new objects to the relevant JSON file following the same schema. IDs should follow the pattern `f1_006`, `f2_006`, etc.

---

### 5.9 `results/` — Output JSON

Each evaluation run saves one file: `eval_<YYYY-MM-DD_HHMMSS>.json`.

**Top-level schema:**
```json
{
  "timestamp": "2026-05-09_120000",
  "functions": {
    "f1": { "function": "f1_demand_query", "results": [...], "average_score": 4.3 },
    "f2": { "function": "f2_resume_recommendation", "results": [...], "average_score": 3.9 },
    "f3": { "function": "f3_skill_analysis", "results": [...], "average_score": 4.2 }
  },
  "system": {
    "total_test_cases": 15,
    "failed_calls": 0,
    "tool_call_success_rate_pct": 100.0,
    "avg_latency_s": 2.8,
    "total_wall_time_s": 42.1,
    "overall_score": 4.13,
    "f1_avg": 4.3,
    "f2_avg": 3.9,
    "f3_avg": 4.2
  }
}
```

`eval_sample.json` is a hand-crafted example showing the expected format — useful for testing the HTML exporter without running a live evaluation.

---

### 5.10 `html_exporter.py` — Report Generator

**Purpose:** Reads a results JSON file, injects the real evaluation data into `template.html`, adds the Match Viz tab, and writes the final `report.html`.

**Usage:**
```bash
# Use the most recent results file automatically
python evaluation/html_exporter.py

# Specify a results file
python evaluation/html_exporter.py --result results/eval_2026-05-09_143022.json

# Custom output filename
python evaluation/html_exporter.py --output my_report.html
```

**What it injects into the template:**

| Injected item | Where | Content |
|---|---|---|
| Match Viz CSS | Before `</style>` | `.match-job-card`, `.match-viz-grid`, SVG overlay styles |
| Match Viz tab button | Before `</nav>` | `<button data-tab="match">🔗 Match Viz</button>` |
| Match Viz HTML | Before `</div><!--/app-container-->` | Full Match Viz section with job selector + panels |
| `EVAL_DATA` JS object | Before `console.log('✅` | Real scores, latencies, metric breakdowns from JSON |
| `MATCH_DATA` JS object | Same location | Job–resume match data for the visualization |
| Score card patch | Same location | Updates score cards + charts with real data |

> **Important for template maintainers:** The exporter relies on these exact string markers in `template.html`:
> - `    </style>` — end of CSS block
> - `        </nav>` — end of tab nav
> - `    </div><!-- /app-container -->` — end of main container
> - `console.log('✅` — start of console log at end of JS IIFE

**`build_match_data(result)`** constructs the Match Viz data. If F2 results are present in the JSON, it uses real output. Otherwise it falls back to illustrative sample data.

**`build_eval_data(result)`** extracts all metric averages, latencies, and table rows from the JSON into a flat object for easy JS injection.

---

### 5.11 `template.html` / `report.html` — Visual Report

| File | Purpose |
|---|---|
| `template.html` | Base HTML template. Contains all CSS, layout, tab structure, and placeholder/sample JS data. Used as the *input* to `html_exporter.py`. |
| `report.html` | The *generated* output. Contains real evaluation data injected by the exporter, plus the Match Viz tab. **This is the file you open in a browser.** |

**Five tabs in `report.html`:**

| Tab | Contents |
|---|---|
| **Overview** | Score cards, system metrics, radar chart, latency chart, test case table |
| **F1 · Demand Query** | Intro card, evaluation principles (3-column), filter chips (Region/Time/Industry), metric bar chart, structured + raw JSON output view |
| **F2 · Resume Match** | Intro card, metric bar chart, skill × role heatmap (with legend), recommendation summary cards |
| **F3 · Skill Analysis** | Intro card, metric bar chart, skill coverage bar chart (with legend), Required vs Preferred skill table |
| **Match Viz** | Intro card, job selector, job posting panel, resume panel, SVG skill connection map (tree diagram), vertical capability breakdown rows |

**F1 filter interaction:** The Region / Time / Industry chips are fully interactive — clicking them updates the metric bar chart and both output views (structured and raw JSON) using pre-defined data sets per filter combination. All logic is client-side JavaScript; no API calls.

---

## 6. Scoring Design

### Two-track scoring

Every function uses a **hybrid** approach:

```
Final Function Score = mean(rule_score, llm_score_1, llm_score_2, ...)
```

| Track | Tool | Pros | Cons |
|---|---|---|---|
| **Rule-based** | `metrics.py` | Fast, free, deterministic | Shallow (keyword presence only) |
| **LLM judge** | `llm_judge.py` via DeepSeek | Captures semantic quality | Costs API calls, slight non-determinism |

### Score scale

| Score | Grade | Meaning |
|---|---|---|
| 4.5 – 5.0 | A | Excellent |
| 4.0 – 4.4 | A− | Good |
| 3.5 – 3.9 | B+ | Above average |
| 3.0 – 3.4 | B | Acceptable |
| 2.5 – 2.9 | C+ | Below average |
| 2.0 – 2.4 | C | Poor |
| < 2.0 | D | Failing |

### Metrics per function

| Metric | Function | Type | Weight in avg |
|---|---|---|---|
| `structure_completeness` | F1 | Rule | 1/3 |
| `filter_adherence` | F1 | LLM | 1/3 |
| `content_quality` | F1 | LLM | 1/3 |
| `recommendation_diversity` | F2 | Rule | 1/3 |
| `role_match_score` | F2 | LLM | 1/3 |
| `skill_gap_accuracy` | F2 | LLM | 1/3 |
| `skill_coverage` | F3 | LLM | 1/3 |
| `required_preferred_distinction` | F3 | LLM | 1/3 |
| `content_quality` | F3 | LLM | 1/3 |

> `structure_completeness` is recorded for F3 but **excluded from `f3_avg`** — it is tracked as a diagnostic signal only.

---

## 7. How to Run an Evaluation

### Step 1 — Environment setup

```bash
# From the project root
pip install -r requirements.txt   # or: uv sync

# Create a .env file
echo "DEEPSEEK_API_KEY=sk-your-key-here" > .env
```

### Step 2 — Smoke test with one case

```bash
python evaluation/run_eval.py --function f1 --cases 1
```

Expected output:
```
=== Function 1 — Demand Query (1 cases) ===
  [F1] Running f1_001 ...
       Score: 4.3  |  Latency: 8.2s  |  Success: True

============================================================
EVALUATION SUMMARY
============================================================
  F1 Demand Query   : 4.3 / 5.0
  Success Rate      : 100.0%
  Avg Latency       : 8.2s
============================================================

Results saved to: evaluation/results/eval_2026-05-10_143022.json
```

### Step 3 — Full evaluation run

```bash
python evaluation/run_eval.py --function all
```

This runs all 15 test cases (5 × F1, 5 × F2, 5 × F3). Expect ~3–8 minutes wall time depending on agent latency.

### Step 4 — Generate the HTML report

```bash
# Picks up the most recent results file automatically
python evaluation/html_exporter.py

# Open in browser
open evaluation/report.html         # macOS
start evaluation/report.html        # Windows
xdg-open evaluation/report.html     # Linux
```

### Step 5 — Re-run a single failing case

```bash
python evaluation/run_eval.py --function f3 --case-id f3_003
```

---

## 8. Current Status & What's Missing

| Component | Status | Owner |
|---|---|---|
| F1 Demand Evaluator | ✅ Complete | — |
| F2 Resume Evaluator | ✅ Complete | — |
| F3 Skill Evaluator (evaluation logic) | ✅ Complete | — |
| `MarketTrendAnalysisSkill` (F1 agent) | ✅ Implemented | — |
| `ResumeMatchingRecommendationSkill` (F2 agent) | ✅ Implemented | — |
| `JobSkillExtractionSkill` role profile path (F3 agent) | ✅ Implemented | — |
| End-to-end integration | ✅ Complete | — |
| HTML report visual (report.html) | ✅ Complete | — |

### Agent binding note

All evaluator-to-agent bindings live in `evaluation/agent_interface.py`. F3 now uses `JobSkillExtractionSkill`, which includes a deterministic `role_skill_profile` path for target-role skill analysis.

---

## 9. Collaborator Handoff: Maintaining Skills (F3)

> **For collaborators maintaining the Skill Analysis path.**

### What the agent needs to do

When called with a query like `"机器学习工程师所需技能分析"`, the agent must return a plain-text response that contains **at minimum** these three sections:

```
required:
  - Python
  - PyTorch / TensorFlow
  - SQL
  - Statistics
  - ...

preferred:
  - Docker / K8s
  - MLOps
  - Spark
  - ...

tools:
  - PyTorch
  - sklearn
  - Git
  - Linux
  - ...
```

The words `required`, `preferred`, and `tools` must appear in the output (any casing) for `check_structure_completeness()` to award full marks.

### Where it is implemented

- Agent wrapper: `tools/core/job_skill_extraction_skill/job_skill_extraction_agent.py`
- MCP function: `tools/core/job_skill_extraction_skill/job_skill_extraction_mcp.py::role_skill_profile`
- Evaluator binding: `evaluation/agent_interface.py`

### Validating your implementation

```bash
# Run only F3 with one case first
python evaluation/run_eval.py --function f3 --cases 1

# Then run all F3 cases
python evaluation/run_eval.py --function f3
```

Check that:
- `success: True` for all cases
- `structure_completeness` ≥ 4.0 (all three section keywords present)
- `f3_avg` ≥ 3.5

---

## 10. Collaborator Handoff: Final Integration

> **For the collaborator doing the final integration and report generation.**

### Prerequisites

Before running the full evaluation:
- [ ] Agent bindings validate through `evaluation/agent_interface.py`
- [ ] `DEEPSEEK_API_KEY` is set in `.env`
- [ ] All three agent classes import successfully from the project root

### Full integration steps

```bash
# 1. Verify all imports work
python -c "
from tools.core.market_trend_analysis_skill.market_trend_analysis_agent import MarketTrendAnalysisSkill
from tools.core.resume_matching_recommendation_skill.resume_matching_recommendation_agent import ResumeMatchingRecommendationSkill
from tools.core.job_skill_extraction_skill.job_skill_extraction_agent import JobSkillExtractionSkill
print('All imports OK')
"

# 2. Run full evaluation (≈3–8 min)
python evaluation/run_eval.py --function all

# 3. Generate the HTML report
python evaluation/html_exporter.py

# 4. Open the report
open evaluation/report.html
```

### How the exporter injects real data

The exporter reads the latest JSON from `results/` and patches the HTML template with:
- Real scores replacing placeholder values in score cards
- Real latency data in the bar chart
- Real per-metric scores in F1/F2/F3 bar charts
- Real per-case comments in the test results table
- Real match data in the Match Viz tab (or illustrative fallback if F2 returned no results)

### If you need to regenerate the report from an existing JSON

```bash
python evaluation/html_exporter.py --result results/eval_2026-05-10_143022.json
```

### Checklist before final submission

- [ ] All 15 test cases have `"success": true`
- [ ] `overall_score` is populated in the JSON `system` block
- [ ] `report.html` opens without JS errors in browser
- [ ] All 5 tabs in the report render correctly
- [ ] F1 filter chips respond (chart + output update) when clicked
- [ ] Match Viz tab: switching jobs updates the skill connection map and capability rows

---

## 11. Adding a New Evaluator

To add a fourth function (e.g., F4):

### 1. Create the evaluator file

```python
# evaluation/evaluators/f4_evaluator.py

from evaluation.evaluators.base_evaluator import BaseEvaluator
from evaluation.metrics import check_structure_completeness
from evaluation.llm_judge import judge_batch

class F4Evaluator(BaseEvaluator):
    FUNCTION_NAME = "f4_your_function"

    CRITERIA_MAP = {
        "metric_one": "Description of what to evaluate for metric one...",
        "metric_two": "Description of what to evaluate for metric two...",
    }

    def _get_agent_class(self):
        from tools.your_module.your_agent import YourAgent
        return YourAgent

    def score(self, output: str, test_case: dict) -> dict:
        scores = {}

        # Optional rule-based check
        struct = check_structure_completeness(output, ["section_a:", "section_b:"])
        scores["structure_completeness"] = struct

        # LLM judge
        llm = judge_batch(self.CRITERIA_MAP, test_case.get("query", ""), output)
        scores.update(llm)

        # Average
        numeric = [struct] + [v["score"] for v in llm.values()]
        scores["f4_avg"] = round(sum(numeric) / len(numeric), 2)
        return scores
```

### 2. Add test cases

Create `test_cases/f4_queries.json` following the same schema as the other test case files.

### 3. Wire into `run_eval.py`

Add a `run_f4()` async function and extend the `if args.function in (...)` blocks.

### 4. Add to `metrics.py`

Define `F4_REQUIRED_SECTIONS` for the rule-based structure check.

---

## 12. Environment Setup

### Dependencies

```bash
# From project root
pip install openai python-dotenv   # if not already in requirements.txt
```

### `.env` file (project root)

```
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
```

### Running from the project root

All evaluation scripts use relative imports anchored to the project root. Always run from there:

```bash
# Correct
cd /path/to/FractFlow
python evaluation/run_eval.py --function all

# Also correct (explicit path)
python /path/to/FractFlow/evaluation/run_eval.py --function all
```

### Python version

Requires Python ≥ 3.10 (for `asyncio.run()` and match-statement compatibility if used).

---

*Last updated: 2026-05-10*
*Maintained by: FractFlow evaluation team*
