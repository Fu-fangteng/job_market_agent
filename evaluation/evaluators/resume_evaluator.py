"""
Function 2 evaluator — Resume Recommendation.
Metrics: role_match_score (LLM), skill_gap_accuracy (LLM), recommendation_diversity (rule).
"""

import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.append(project_root)

from evaluation.evaluators.base_evaluator import BaseEvaluator
from evaluation.metrics import check_recommendation_diversity
from evaluation.llm_judge import judge_batch


class ResumeEvaluator(BaseEvaluator):
    """Evaluator for Function 2: resume-based job recommendation."""

    FUNCTION_NAME = "f2_resume_recommendation"

    CRITERIA_MAP = {
        "role_match_score": (
            "Do the recommended job roles genuinely match the candidate's background described in the resume? "
            "Consider skills, experience level, education, and stated preferences. "
            "Score higher if recommendations are tailored and well-justified."
        ),
        "skill_gap_accuracy": (
            "Are the identified missing skills (skill gaps) accurate and relevant for the recommended roles? "
            "Score higher if gaps are specific, actionable, and correctly distinguish what the candidate lacks "
            "versus what they already have."
        ),
    }

    def _get_agent_class(self):
        from evaluation.agent_interface import get_agent_class
        return get_agent_class("f2")

    def score(self, output: str, test_case: dict) -> dict:
        scores = {}

        # Rule-based: recommendation diversity
        diversity_score = check_recommendation_diversity(output, min_distinct=2)
        scores["recommendation_diversity"] = diversity_score

        # Build rich context for LLM judge including resume text
        resume_text = test_case.get("resume_text", "")
        query = test_case.get("query", "")
        context = f"Resume:\n{resume_text}\n\nQuery: {query}"

        # LLM judge: role_match_score + skill_gap_accuracy
        llm_scores = judge_batch(self.CRITERIA_MAP, context, output)
        scores.update(llm_scores)

        # Compute function average
        numeric = [diversity_score] + [v["score"] for v in llm_scores.values()]
        scores["f2_avg"] = round(sum(numeric) / len(numeric), 2)

        return scores
