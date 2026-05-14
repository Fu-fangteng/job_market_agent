"""
Abstract base evaluator for the Job Market Intelligence evaluation framework.
"""

import os
import sys
import time
import asyncio
from abc import ABC, abstractmethod
from typing import Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.append(project_root)


class BaseEvaluator(ABC):
    """
    Abstract base for all function evaluators.

    Subclasses implement score() and provide FUNCTION_NAME + CRITERIA_MAP.
    run() is generic: it calls the agent, measures latency, then delegates to score().
    """

    FUNCTION_NAME: str = "base"

    def __init__(self):
        self._results: list = []

    async def run(self, test_case: dict) -> dict:
        """
        Run a single test case end-to-end:
        1. Call the agent with test_case['query']
        2. Measure latency
        3. Delegate scoring to score()
        4. Return structured result dict
        """
        from FractFlow.tool_template import ToolTemplate

        query = test_case.get("query", "")
        agent_class = self._get_agent_class()

        start = time.monotonic()
        success = True
        output = ""
        error_msg = ""

        try:
            output = await agent_class._mcp_tool_function(query)
        except Exception as exc:
            success = False
            error_msg = str(exc)
            output = ""

        latency = round(time.monotonic() - start, 2)

        scores = {}
        if success and output:
            scores = self.score(output, test_case)

        result = {
            "id": test_case.get("id", "unknown"),
            "function": self.FUNCTION_NAME,
            "query": query,
            "success": success,
            "latency_s": latency,
            "output_preview": output[:400] if output else "",
            "scores": scores,
            "error": error_msg,
        }
        self._results.append(result)
        return result

    @abstractmethod
    def score(self, output: str, test_case: dict) -> dict:
        """
        Score the agent output against the test case expectations.
        Returns a dict of {metric_name: float} or {metric_name: {"score", "reason"}}.
        """

    @abstractmethod
    def _get_agent_class(self):
        """Return the ToolTemplate subclass to call."""

    def average_score(self) -> Optional[float]:
        """Compute mean of all numeric metric scores across accumulated results."""
        all_scores = []
        for r in self._results:
            for v in r.get("scores", {}).values():
                if isinstance(v, (int, float)):
                    all_scores.append(float(v))
                elif isinstance(v, dict) and "score" in v:
                    all_scores.append(float(v["score"]))
        if not all_scores:
            return None
        return round(sum(all_scores) / len(all_scores), 2)

    def to_dict(self) -> dict:
        return {
            "function": self.FUNCTION_NAME,
            "results": self._results,
            "average_score": self.average_score(),
        }
