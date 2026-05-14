"""
Function 1 evaluator — Demand Query.
Metrics: structure_completeness (rule), filter_adherence (LLM), content_quality (LLM).
"""

import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.append(project_root)

from evaluation.evaluators.base_evaluator import BaseEvaluator
from evaluation.metrics import check_structure_completeness, F1_REQUIRED_SECTIONS
from evaluation.llm_judge import judge_batch


class DemandEvaluator(BaseEvaluator):
    """Evaluator for Function 1: demand query (market trend analysis)."""

    FUNCTION_NAME = "f1_demand_query"

    CRITERIA_MAP = {
        "filter_adherence": (
            "Did the output correctly apply the filtering constraints specified in the query "
            "(e.g., location, time range, company type, industry, seniority)? "
            "Score higher if all specified filters are reflected in the output."
        ),
        "content_quality": (
            "Rate the depth, accuracy, and credibility of the market analysis. "
            "Is the role demand ranking plausible? Are skill trends well-supported with evidence? "
            "Score higher for concrete data points, named companies, and clear trend reasoning."
        ),
    }

    def _get_agent_class(self):
        from evaluation.agent_interface import get_agent_class
        return get_agent_class("f1")

    def score(self, output: str, test_case: dict) -> dict:
        scores = {}

        # Rule-based: structure completeness
        struct_score = check_structure_completeness(output, F1_REQUIRED_SECTIONS)
        scores["structure_completeness"] = struct_score

        # LLM judge: filter_adherence + content_quality
        context = test_case.get("query", "")
        llm_scores = judge_batch(self.CRITERIA_MAP, context, output)
        scores.update(llm_scores)

        # Compute function average
        numeric = [struct_score] + [v["score"] for v in llm_scores.values()]
        scores["f1_avg"] = round(sum(numeric) / len(numeric), 2)

        return scores
