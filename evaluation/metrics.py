"""
Rule-based metric helpers for the Job Market Intelligence evaluation framework.
"""

from typing import List


# Required output sections per function
F1_REQUIRED_SECTIONS = [
    "success:",
    "analysis_summary:",
    "role_demand_ranking:",
    "skill_frequency_ranking:",
    "trend_notes:",
]

F2_REQUIRED_SECTIONS = [
    "recommended_roles",
    "match_score",
    "matched_skills",
    "missing",
    "reason",
]

F3_REQUIRED_SECTIONS = [
    "required",
    "preferred",
    "tools",
]


def check_structure_completeness(output: str, required_sections: List[str]) -> float:
    """
    Check what fraction of required section keywords appear in the output.

    Returns a score from 1.0 to 5.0 mapped linearly from 0%-100% coverage.
    """
    output_lower = output.lower()
    found = sum(1 for s in required_sections if s.lower() in output_lower)
    ratio = found / len(required_sections) if required_sections else 1.0
    # Map [0,1] -> [1,5]
    return round(1.0 + ratio * 4.0, 1)


def check_recommendation_diversity(output: str, min_distinct: int = 2) -> float:
    """
    Estimate whether the output recommends at least min_distinct distinct role types.

    Uses a heuristic keyword list of common role categories.
    Returns 5.0 if diverse enough, 2.0 if too narrow.
    """
    role_keywords = [
        "数据分析", "data analyst",
        "机器学习", "machine learning",
        "数据科学", "data scientist",
        "算法工程师", "algorithm engineer",
        "大数据", "big data",
        "数据工程", "data engineer",
        "nlp", "自然语言",
        "产品经理", "product manager",
        "ai工程", "ai engineer",
        "商业智能", "bi engineer",
        "数据仓库", "data warehouse",
        "计算机视觉", "computer vision",
    ]
    output_lower = output.lower()
    matched = set()
    for kw in role_keywords:
        if kw in output_lower:
            matched.add(kw)

    distinct = len(matched)
    if distinct >= min_distinct * 2:
        return 5.0
    elif distinct >= min_distinct:
        return 4.0
    elif distinct == 1:
        return 2.5
    else:
        return 1.5


def compute_tool_call_success_rate(total: int, failed: int) -> float:
    """
    Returns the fraction of successful tool calls as a percentage (0-100).
    """
    if total == 0:
        return 100.0
    return round((total - failed) / total * 100, 1)


def compute_overall_score(f1_score: float, f2_score: float, f3_score: float) -> float:
    """Weighted average of three function scores (equal weight)."""
    return round((f1_score + f2_score + f3_score) / 3, 2)


def score_to_grade(score: float) -> str:
    """Convert a 1-5 score to a letter grade for display."""
    if score >= 4.5:
        return "A"
    elif score >= 4.0:
        return "A-"
    elif score >= 3.5:
        return "B+"
    elif score >= 3.0:
        return "B"
    elif score >= 2.5:
        return "C+"
    elif score >= 2.0:
        return "C"
    else:
        return "D"
