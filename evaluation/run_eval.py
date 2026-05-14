"""
Evaluation CLI runner for the Job Market Intelligence Agent.

Usage:
    python evaluation/run_eval.py --function all
    python evaluation/run_eval.py --function f1
    python evaluation/run_eval.py --function f2 --cases 2
    python evaluation/run_eval.py --function f3 --case-id f3_001
"""

import os
import sys
import json
import asyncio
import argparse
import time
from datetime import datetime
from types import SimpleNamespace

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..'))
sys.path.append(project_root)
sys.path.append(current_dir)

from evaluation.evaluators.demand_evaluator import DemandEvaluator
from evaluation.evaluators.resume_evaluator import ResumeEvaluator
from evaluation.evaluators.skill_evaluator import SkillEvaluator
from evaluation.metrics import compute_overall_score, compute_tool_call_success_rate


RESULTS_DIR = os.path.join(current_dir, "results")
TEST_CASES_DIR = os.path.join(current_dir, "test_cases")


def load_test_cases(filename: str, limit: int = None, case_id: str = None) -> list:
    path = os.path.join(TEST_CASES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        cases = json.load(f)
    if case_id:
        cases = [c for c in cases if c.get("id") == case_id]
    if limit:
        cases = cases[:limit]
    return cases


def _extract_avg(result_dict: dict, avg_key: str) -> float:
    """Pull a numeric average score from a result's scores dict."""
    scores = result_dict.get("scores", {})
    val = scores.get(avg_key)
    if isinstance(val, (int, float)):
        return float(val)
    return 0.0


async def run_f1(cases: list) -> dict:
    evaluator = DemandEvaluator()
    for case in cases:
        print(f"  [F1] Running {case['id']} ...")
        result = await evaluator.run(case)
        avg = result["scores"].get("f1_avg", "—")
        latency = result["latency_s"]
        print(f"       Score: {avg}  |  Latency: {latency}s  |  Success: {result['success']}")
    return evaluator.to_dict()


async def run_f2(cases: list) -> dict:
    evaluator = ResumeEvaluator()
    for case in cases:
        # Merge resume text into query for the agent
        full_query = f"{case.get('query', '')}\n\nResume:\n{case.get('resume_text', '')}"
        case_with_resume = {**case, "query": full_query}
        print(f"  [F2] Running {case['id']} ({case.get('label','')}) ...")
        result = await evaluator.run(case_with_resume)
        avg = result["scores"].get("f2_avg", "—")
        latency = result["latency_s"]
        print(f"       Score: {avg}  |  Latency: {latency}s  |  Success: {result['success']}")
    return evaluator.to_dict()


async def run_f3(cases: list) -> dict:
    evaluator = SkillEvaluator()
    for case in cases:
        print(f"  [F3] Running {case['id']} ...")
        result = await evaluator.run(case)
        avg = result["scores"].get("f3_avg", "—")
        latency = result["latency_s"]
        print(f"       Score: {avg}  |  Latency: {latency}s  |  Success: {result['success']}")
    return evaluator.to_dict()


async def main(args):
    if args.result:
        from evaluation.html_exporter import main as export_html

        export_html(SimpleNamespace(result=args.result, output=args.output))
        return {}

    os.makedirs(RESULTS_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    limit = args.cases
    case_id = args.case_id

    summary = {
        "timestamp": timestamp,
        "functions": {},
        "system": {},
    }

    wall_start = time.monotonic()

    if args.function in ("all", "f1"):
        cases = load_test_cases("demand_queries.json", limit=limit, case_id=case_id)
        print(f"\n=== Function 1 — Demand Query ({len(cases)} cases) ===")
        summary["functions"]["f1"] = await run_f1(cases)

    if args.function in ("all", "f2"):
        cases = load_test_cases("resumes.json", limit=limit, case_id=case_id)
        print(f"\n=== Function 2 — Resume Recommendation ({len(cases)} cases) ===")
        summary["functions"]["f2"] = await run_f2(cases)

    if args.function in ("all", "f3"):
        cases = load_test_cases("skill_queries.json", limit=limit, case_id=case_id)
        print(f"\n=== Function 3 — Skill Analysis ({len(cases)} cases) ===")
        summary["functions"]["f3"] = await run_f3(cases)

    total_wall = round(time.monotonic() - wall_start, 1)

    # Compute system-level metrics
    all_results = []
    for fn_data in summary["functions"].values():
        all_results.extend(fn_data.get("results", []))

    total_calls = len(all_results)
    failed_calls = sum(1 for r in all_results if not r.get("success", True))
    avg_latency = (
        round(sum(r["latency_s"] for r in all_results) / total_calls, 2)
        if total_calls else 0.0
    )

    f1_avg = summary["functions"].get("f1", {}).get("average_score") or 0.0
    f2_avg = summary["functions"].get("f2", {}).get("average_score") or 0.0
    f3_avg = summary["functions"].get("f3", {}).get("average_score") or 0.0

    # Only include functions that were actually run
    run_avgs = [v for v in [f1_avg, f2_avg, f3_avg] if v > 0]
    overall = round(sum(run_avgs) / len(run_avgs), 2) if run_avgs else 0.0

    summary["system"] = {
        "total_test_cases": total_calls,
        "failed_calls": failed_calls,
        "tool_call_success_rate_pct": compute_tool_call_success_rate(total_calls, failed_calls),
        "avg_latency_s": avg_latency,
        "total_wall_time_s": total_wall,
        "overall_score": overall,
        "f1_avg": f1_avg,
        "f2_avg": f2_avg,
        "f3_avg": f3_avg,
    }

    # Print summary table
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"  Overall Score     : {overall} / 5.0")
    if f1_avg:
        print(f"  F1 Demand Query   : {f1_avg} / 5.0")
    if f2_avg:
        print(f"  F2 Resume Match   : {f2_avg} / 5.0")
    if f3_avg:
        print(f"  F3 Skill Analysis : {f3_avg} / 5.0")
    print(f"  Success Rate      : {summary['system']['tool_call_success_rate_pct']}%")
    print(f"  Avg Latency       : {avg_latency}s")
    print(f"  Total Wall Time   : {total_wall}s")
    print("=" * 60)

    # Save results
    out_path = os.path.join(RESULTS_DIR, f"eval_{timestamp}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to: {out_path}")
    print("Run html_exporter.py to generate the visual report.")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Job Market Intelligence evaluation")
    parser.add_argument(
        "--function",
        choices=["all", "f1", "f2", "f3"],
        default="all",
        help="Which function to evaluate (default: all)",
    )
    parser.add_argument(
        "--cases",
        type=int,
        default=None,
        help="Limit number of test cases per function",
    )
    parser.add_argument(
        "--case-id",
        type=str,
        default=None,
        help="Run a specific test case by ID (e.g. f1_001)",
    )
    parser.add_argument(
        "--result",
        type=str,
        default=None,
        help="Path to existing results JSON (skips running eval, goes straight to export)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="report.html",
        help="HTML report output filename when --result is provided",
    )
    args = parser.parse_args()

    asyncio.run(main(args))
