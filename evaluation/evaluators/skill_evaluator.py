"""
Function 3 evaluator — Skill Analysis.
Metrics: skill_coverage (LLM), required_preferred_distinction (LLM), content_quality (LLM).
"""

import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.append(project_root)

from evaluation.evaluators.base_evaluator import BaseEvaluator
from evaluation.metrics import check_structure_completeness, F3_REQUIRED_SECTIONS
from evaluation.llm_judge import judge_batch


class SkillEvaluator(BaseEvaluator):
    """Evaluator for Function 3: target role skill requirement analysis."""

    FUNCTION_NAME = "f3_skill_analysis"

    CRITERIA_MAP = {
        "skill_coverage": (
            "Does the output capture the core skills typically required for this role? "
            "Compare against well-known industry expectations. "
            "Score higher if both must-have technical skills and soft skills are present."
        ),
        "required_preferred_distinction": (
            "Does the output clearly distinguish between required (must-have) skills "
            "and preferred (nice-to-have / bonus) skills? "
            "Score higher if the split is sensible and actionable for a job seeker."
        ),
        "content_quality": (
            "Rate the overall depth and usefulness of the skill analysis. "
            "Does it cover tools, experience requirements, education requirements, and trends? "
            "Score higher for comprehensive, well-structured analysis."
        ),
    }

    def _get_agent_class(self):
        from evaluation.agent_interface import get_agent_class
        return get_agent_class("f3")

    def score(self, output: str, test_case: dict) -> dict:
        scores = {}

        # Rule-based: structural section presence
        struct_score = check_structure_completeness(output, F3_REQUIRED_SECTIONS)
        scores["structure_completeness"] = struct_score

        # LLM judge: skill_coverage + required_preferred_distinction + content_quality
        context = test_case.get("query", "")
        expected_required = test_case.get("expected_required", [])
        expected_preferred = test_case.get("expected_preferred", [])
        if expected_required or expected_preferred:
            context += (
                f"\nExpected required skills (reference): {expected_required}"
                f"\nExpected preferred skills (reference): {expected_preferred}"
            )

        llm_scores = judge_batch(self.CRITERIA_MAP, context, output)
        scores.update(llm_scores)

        # Compute function average (exclude structure from LLM average)
        llm_numeric = [v["score"] for v in llm_scores.values()]
        scores["f3_avg"] = round(sum(llm_numeric) / len(llm_numeric), 2)

        return scores
