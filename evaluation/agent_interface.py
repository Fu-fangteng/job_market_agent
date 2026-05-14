"""
Agent interface bindings for the Job Market Intelligence evaluation framework.

The evaluated functions route to the smallest stable agent that exercises the
needed skill path:

- F1 uses MarketTrendAnalysisSkill directly for stable evaluation. The
  production composite agent can still run search before trend analysis.
- F2 uses ResumeMatchingRecommendationSkill directly for deterministic
  resume-to-role matching.
- F3 uses JobSkillExtractionSkill directly for target-role skill profiles.

Keeping this mapping in one file makes it easy to swap a function to a
dedicated skill agent later without touching each evaluator.
"""

from typing import Type

from FractFlow.tool_template import ToolTemplate
from tools.composite.job_market_intelligence_agent import JobMarketIntelligenceAgent
from tools.core.job_skill_extraction_skill.job_skill_extraction_agent import JobSkillExtractionSkill
from tools.core.market_trend_analysis_skill.market_trend_analysis_agent import MarketTrendAnalysisSkill
from tools.core.resume_matching_recommendation_skill.resume_matching_recommendation_agent import ResumeMatchingRecommendationSkill


AGENT_CLASS_BY_FUNCTION = {
    "f1": MarketTrendAnalysisSkill,
    "f2": ResumeMatchingRecommendationSkill,
    "f3": JobSkillExtractionSkill,
}


def get_agent_class(function_key: str) -> Type[ToolTemplate]:
    """Return the ToolTemplate subclass used to evaluate a function key."""
    normalized = function_key.lower().strip()
    if normalized not in AGENT_CLASS_BY_FUNCTION:
        valid = ", ".join(sorted(AGENT_CLASS_BY_FUNCTION))
        raise ValueError(f"Unknown function key: {function_key}. Expected one of: {valid}")
    return AGENT_CLASS_BY_FUNCTION[normalized]


def validate_agent_interfaces() -> None:
    """Validate that all configured agent classes satisfy ToolTemplate requirements."""
    for function_key, agent_class in AGENT_CLASS_BY_FUNCTION.items():
        if not issubclass(agent_class, ToolTemplate):
            raise TypeError(f"{function_key} agent is not a ToolTemplate subclass: {agent_class}")
        agent_class._validate_configuration()
