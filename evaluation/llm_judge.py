"""
LLM-as-Judge scorer for the Job Market Intelligence evaluation framework.

Uses DeepSeek to score agent outputs on a 1.0-5.0 scale for qualitative metrics.
"""

import os
import sys
import json
import re

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..'))
sys.path.append(project_root)

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
        )
    return _client


JUDGE_SYSTEM_PROMPT = """You are a strict but fair evaluation judge for an AI job market intelligence system.
Score the agent output on the given criterion using a 1.0-5.0 scale.

Scoring guide:
5.0 — Excellent: fully meets the criterion, accurate, complete, well-reasoned
4.0 — Good: mostly meets the criterion with minor gaps
3.0 — Acceptable: partially meets the criterion, noticeable issues
2.0 — Poor: significant gaps or inaccuracies
1.0 — Failing: does not meet the criterion at all

Always respond with valid JSON only:
{"score": <float 1.0-5.0>, "reason": "<one concise sentence explaining the score>"}"""


def judge(criterion: str, context: str, output: str, max_retries: int = 2) -> dict:
    """
    Score an agent output on a qualitative criterion.

    Args:
        criterion: The metric being evaluated (e.g. 'content_quality').
        context:   The original query / test case context.
        output:    The agent's output text to evaluate.
        max_retries: Number of retry attempts on parse failure.

    Returns:
        dict with keys 'score' (float 1.0-5.0) and 'reason' (str).
    """
    user_prompt = f"""Criterion: {criterion}

Original query / context:
{context}

Agent output to evaluate:
{output}

Respond with JSON only: {{"score": <1.0-5.0>, "reason": "<one sentence>"}}"""

    client = _get_client()

    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=200,
            )
            raw = response.choices[0].message.content.strip()

            # Strip markdown code fences if present
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)

            parsed = json.loads(raw)
            score = float(parsed["score"])
            score = max(1.0, min(5.0, score))
            return {"score": round(score, 1), "reason": str(parsed.get("reason", ""))}

        except (json.JSONDecodeError, KeyError, ValueError):
            if attempt == max_retries:
                return {"score": 3.0, "reason": "Judge parse failed after retries; defaulting to 3.0"}

    return {"score": 3.0, "reason": "Unexpected judge failure"}


def judge_batch(criteria_map: dict, context: str, output: str) -> dict:
    """
    Run multiple criteria judgements for a single output.

    Args:
        criteria_map: dict of {metric_name: criterion_description}
        context:      The original query context.
        output:       The agent output text.

    Returns:
        dict of {metric_name: {"score": float, "reason": str}}
    """
    results = {}
    for metric_name, criterion_desc in criteria_map.items():
        results[metric_name] = judge(criterion_desc, context, output)
    return results
