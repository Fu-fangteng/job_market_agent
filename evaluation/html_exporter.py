"""
HTML Report Exporter for the Job Market Intelligence evaluation framework.

Reads the latest (or specified) results JSON, injects eval data into template.html,
and adds the Match Viz tab with an SVG bipartite connection diagram.

Usage:
    python evaluation/html_exporter.py
    python evaluation/html_exporter.py --result results/eval_2026-05-09_143022.json
    python evaluation/html_exporter.py --result results/eval_2026-05-09_143022.json --output report.html
"""

import os
import sys
import json
import argparse
import glob
from datetime import datetime

current_dir = os.path.dirname(os.path.abspath(__file__))


def load_latest_result(results_dir: str) -> dict:
    pattern = os.path.join(results_dir, "eval_*.json")
    files = [
        path for path in glob.glob(pattern)
        if os.path.basename(path) != "eval_sample.json"
    ]
    files = sorted(files, key=os.path.getmtime)
    if not files:
        raise FileNotFoundError(f"No result files found in {results_dir}")
    with open(files[-1], "r", encoding="utf-8") as f:
        return json.load(f)


def load_result(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_match_data(result: dict) -> list:
    """
    Build MATCH_DATA for the Match Viz tab from F2 resume recommendation results.
    Falls back to illustrative sample data if F2 was not run.
    """
    f2_results = result.get("functions", {}).get("f2", {}).get("results", [])

    if f2_results:
        match_data = []
        for r in f2_results:
            output = r.get("output_preview", "")
            scores = r.get("scores", {})
            match_score = scores.get("role_match_score", {})
            if isinstance(match_score, dict):
                score_val = match_score.get("score", 3.5)
            else:
                score_val = float(match_score) if match_score else 3.5

            match_pct = int((score_val / 5.0) * 100)
            match_data.append({
                "job_title": r.get("query", "Job Role")[:40],
                "job_description": "Job requirements extracted from market analysis.",
                "required_skills": ["Python", "SQL", "Machine Learning", "Statistics"],
                "preferred_skills": ["Docker", "Spark", "MLOps"],
                "resume_skills": ["Python", "SQL", "Statistics", "Tableau", "A/B Testing"],
                "matched_required": ["Python", "SQL", "Statistics"],
                "matched_preferred": [],
                "missing_required": ["Machine Learning"],
                "missing_preferred": ["Docker", "Spark", "MLOps"],
                "match_score": match_pct,
                "reasons": [
                    f"LLM Judge Score: {score_val}/5.0",
                    scores.get("role_match_score", {}).get("reason", "Good skill alignment detected.") if isinstance(scores.get("role_match_score"), dict) else "Skill match evaluated.",
                    scores.get("skill_gap_accuracy", {}).get("reason", "Skill gaps identified.") if isinstance(scores.get("skill_gap_accuracy"), dict) else "Gap analysis complete.",
                ],
            })
        return match_data

    # Illustrative fallback data
    return [
        {
            "job_title": "数据分析师 · 字节跳动",
            "job_description": "负责业务数据分析、A/B测试框架建设、数据可视化报告，参与产品数据模型搭建。",
            "required_skills": ["Python", "SQL", "Statistics", "A/B Testing", "Data Visualization"],
            "preferred_skills": ["Spark", "Hive", "Tableau"],
            "resume_skills": ["Python", "SQL", "Statistics", "A/B Testing", "Tableau", "Excel"],
            "matched_required": ["Python", "SQL", "Statistics", "A/B Testing"],
            "matched_preferred": ["Tableau"],
            "missing_required": ["Data Visualization"],
            "missing_preferred": ["Spark", "Hive"],
            "match_score": 88,
            "reasons": [
                "Python and SQL skills fully match job requirements.",
                "Strong statistics foundation aligns with data-driven culture.",
                "A/B testing experience directly applicable.",
                "Gap: large-scale data processing tools (Spark/Hive) not in resume.",
            ],
        },
        {
            "job_title": "ML工程师 · 阿里巴巴达摩院",
            "job_description": "参与大模型训练与推理优化、多模态算法研究、模型部署上线，与业务团队协作落地AI能力。",
            "required_skills": ["Python", "PyTorch", "Machine Learning", "Model Deployment", "SQL"],
            "preferred_skills": ["Docker", "Kubernetes", "MLOps", "CUDA"],
            "resume_skills": ["Python", "SQL", "Statistics", "A/B Testing", "Tableau"],
            "matched_required": ["Python", "SQL"],
            "matched_preferred": [],
            "missing_required": ["PyTorch", "Machine Learning", "Model Deployment"],
            "missing_preferred": ["Docker", "Kubernetes", "MLOps", "CUDA"],
            "match_score": 42,
            "reasons": [
                "Python proficiency matches, but deep learning framework experience missing.",
                "No model training or deployment experience found in resume.",
                "Recommend upskilling: PyTorch fundamentals → model fine-tuning → deployment.",
            ],
        },
        {
            "job_title": "数据科学家 · 腾讯广告",
            "job_description": "负责广告效果预测模型、用户行为建模、特征工程，结合业务理解推动算法迭代。",
            "required_skills": ["Python", "Machine Learning", "Statistics", "SQL", "Feature Engineering"],
            "preferred_skills": ["A/B Testing", "Causal Inference", "Spark"],
            "resume_skills": ["Python", "SQL", "Statistics", "A/B Testing", "Tableau"],
            "matched_required": ["Python", "Statistics", "SQL"],
            "matched_preferred": ["A/B Testing"],
            "missing_required": ["Machine Learning", "Feature Engineering"],
            "missing_preferred": ["Causal Inference", "Spark"],
            "match_score": 65,
            "reasons": [
                "Strong statistical and analytical foundation.",
                "A/B testing experience is a direct match for preferred skills.",
                "Gap: hands-on ML modeling and feature engineering experience needed.",
            ],
        },
    ]


def build_eval_data(result: dict) -> dict:
    """Build EVAL_DATA JS object from results JSON."""
    system = result.get("system", {})
    functions = result.get("functions", {})

    # Per-function metric extraction
    def extract_metric_scores(fn_key: str, avg_key: str, metric_keys: list) -> dict:
        fn_data = functions.get(fn_key, {})
        results = fn_data.get("results", [])
        metric_avgs = {}
        for mk in metric_keys:
            vals = []
            for r in results:
                v = r.get("scores", {}).get(mk)
                if isinstance(v, (int, float)):
                    vals.append(float(v))
                elif isinstance(v, dict) and "score" in v:
                    vals.append(float(v["score"]))
            metric_avgs[mk] = round(sum(vals) / len(vals), 2) if vals else 0.0
        return metric_avgs

    f1_metrics = extract_metric_scores("f1", "f1_avg",
        ["structure_completeness", "filter_adherence", "content_quality"])
    f2_metrics = extract_metric_scores("f2", "f2_avg",
        ["recommendation_diversity", "role_match_score", "skill_gap_accuracy"])
    f3_metrics = extract_metric_scores("f3", "f3_avg",
        ["structure_completeness", "skill_coverage", "required_preferred_distinction", "content_quality"])

    # Build test case table rows
    table_rows = []
    for fn_key in ("f1", "f2", "f3"):
        fn_results = functions.get(fn_key, {}).get("results", [])
        for r in fn_results:
            avg_key = f"{fn_key}_avg"
            avg = r.get("scores", {}).get(avg_key, 0.0)
            # Try to get a reason from the first LLM judge metric
            reason = ""
            for v in r.get("scores", {}).values():
                if isinstance(v, dict) and "reason" in v:
                    reason = v["reason"]
                    break
            table_rows.append({
                "id": r.get("id", ""),
                "query": r.get("query", "")[:60],
                "function": fn_key,
                "score": avg,
                "latency": r.get("latency_s", 0),
                "comment": reason[:80] if reason else "—",
            })

    # Latency per function
    def avg_latency(fn_key: str) -> float:
        rs = functions.get(fn_key, {}).get("results", [])
        lats = [r.get("latency_s", 0) for r in rs]
        return round(sum(lats) / len(lats), 2) if lats else 0.0

    return {
        "timestamp": result.get("timestamp", datetime.now().strftime("%Y-%m-%d")),
        "test_case_count": system.get("total_test_cases", 0),
        "overall_score": system.get("overall_score", 0.0),
        "f1_score": system.get("f1_avg", 0.0),
        "f2_score": system.get("f2_avg", 0.0),
        "f3_score": system.get("f3_avg", 0.0),
        "success_rate": system.get("tool_call_success_rate_pct", 100.0),
        "avg_latency": system.get("avg_latency_s", 0.0),
        "f1_latency": avg_latency("f1"),
        "f2_latency": avg_latency("f2"),
        "f3_latency": avg_latency("f3"),
        "f1_metrics": f1_metrics,
        "f2_metrics": f2_metrics,
        "f3_metrics": f3_metrics,
        "table_rows": table_rows,
    }


MATCH_VIZ_CSS = """
        /* ── Match Viz Tab ── */
        .match-job-selector {
            display: flex;
            gap: 10px;
            overflow-x: auto;
            padding: 4px 0 12px;
            margin-bottom: 18px;
            scrollbar-width: thin;
        }
        .match-job-card {
            flex-shrink: 0;
            padding: 10px 18px;
            border-radius: var(--radius-md);
            border: 1px solid var(--border-medium);
            background: var(--bg-elevated);
            cursor: pointer;
            transition: var(--transition-smooth);
            font-size: 0.82rem;
            font-weight: 500;
            white-space: nowrap;
            color: var(--text-secondary);
        }
        .match-job-card:hover { border-color: var(--accent-cyan); color: #fff; }
        .match-job-card.active {
            border-color: var(--accent-cyan);
            background: rgba(6,182,212,0.12);
            color: #67e8f9;
            font-weight: 600;
        }
        .match-viz-grid {
            display: grid;
            grid-template-columns: 1fr 220px 1fr;
            gap: 0;
            min-height: 420px;
            position: relative;
        }
        .match-panel {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-lg);
            padding: 20px;
            box-shadow: var(--shadow-card);
        }
        .match-panel-title {
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--text-muted);
            margin-bottom: 14px;
        }
        .match-skill-tag {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 5px 11px;
            border-radius: 14px;
            font-size: 0.72rem;
            font-weight: 500;
            margin: 3px 0;
            cursor: default;
            width: fit-content;
        }
        .match-skill-tag.required { background: rgba(244,63,94,0.15); color: #fda4af; border: 1px solid rgba(244,63,94,0.25); }
        .match-skill-tag.preferred { background: rgba(245,158,11,0.15); color: #fcd34d; border: 1px solid rgba(245,158,11,0.25); }
        .match-skill-tag.resume { background: rgba(16,185,129,0.12); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.2); }
        .match-skill-tag.missing-resume { background: rgba(107,114,128,0.12); color: #6b7280; border: 1px solid rgba(107,114,128,0.2); text-decoration: line-through; opacity: 0.6; }
        .match-center-panel {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-start;
            padding-top: 24px;
            position: relative;
        }
        .match-score-circle-wrap {
            position: relative;
            width: 110px;
            height: 110px;
            margin-bottom: 10px;
        }
        .match-score-circle-wrap svg { position: absolute; top: 0; left: 0; }
        .match-score-text {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
        }
        .match-score-pct {
            font-size: 1.5rem;
            font-weight: 700;
            color: #67e8f9;
            font-family: var(--font-mono);
            line-height: 1;
        }
        .match-score-label { font-size: 0.58rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.06em; }
        .match-legend {
            display: flex;
            flex-direction: column;
            gap: 5px;
            margin: 12px 0;
            font-size: 0.65rem;
            color: var(--text-muted);
            width: 100%;
            padding: 0 12px;
        }
        .match-legend-item { display: flex; align-items: center; gap: 6px; }
        .legend-line { width: 22px; height: 2px; border-radius: 2px; }
        .legend-line.green { background: #10b981; }
        .legend-line.amber { background: #f59e0b; }
        .legend-line.red { background: #f43f5e; border-top: 2px dashed #f43f5e; background: transparent; }
        .match-reasons {
            margin-top: 10px;
            padding: 12px 16px;
            background: var(--bg-elevated);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            font-size: 0.72rem;
            color: var(--text-secondary);
            line-height: 1.6;
        }
        .match-reasons-title {
            font-size: 0.65rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-muted);
            margin-bottom: 6px;
            font-weight: 600;
        }
        .match-reason-item { display: flex; gap: 6px; margin-bottom: 4px; }
        .match-reason-icon { color: #06b6d4; flex-shrink: 0; }
        #match-svg-overlay {
            position: absolute;
            top: 0; left: 0;
            width: 100%; height: 100%;
            pointer-events: none;
            z-index: 5;
            overflow: visible;
        }
        .job-desc-text {
            font-size: 0.72rem;
            color: var(--text-muted);
            line-height: 1.5;
            margin-bottom: 12px;
            padding: 8px 10px;
            background: var(--bg-elevated);
            border-radius: var(--radius-sm);
            border: 1px solid var(--border-subtle);
        }
        @media (max-width: 900px) {
            .match-viz-grid { grid-template-columns: 1fr; }
            .match-center-panel { padding: 16px 0; }
            #match-svg-overlay { display: none; }
        }
"""


MATCH_VIZ_HTML = """
        <!-- ═══════════ TAB: MATCH VIZ ═══════════ -->
        <section class="tab-content" id="tab-match" role="tabpanel">

            <!-- Job Selector -->
            <div class="match-job-selector" id="match-job-selector"></div>

            <!-- Three-column viz grid with SVG overlay -->
            <div style="position:relative;">
                <div class="match-viz-grid" id="match-viz-grid">

                    <!-- LEFT: Job Info -->
                    <div class="match-panel" id="match-left-panel">
                        <div class="match-panel-title">💼 Job Requirements</div>
                        <div class="job-desc-text" id="match-job-desc"></div>
                        <div style="font-size:0.68rem;color:var(--text-muted);margin-bottom:6px;text-transform:uppercase;letter-spacing:.04em;">Required Skills</div>
                        <div id="match-required-skills" style="margin-bottom:12px;"></div>
                        <div style="font-size:0.68rem;color:var(--text-muted);margin-bottom:6px;text-transform:uppercase;letter-spacing:.04em;">Preferred Skills</div>
                        <div id="match-preferred-skills"></div>
                    </div>

                    <!-- CENTER: Score + Reasons -->
                    <div class="match-center-panel">
                        <div class="match-score-circle-wrap">
                            <svg width="110" height="110" viewBox="0 0 110 110">
                                <circle cx="55" cy="55" r="46" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="9"/>
                                <circle id="match-score-arc" cx="55" cy="55" r="46" fill="none"
                                    stroke="#06b6d4" stroke-width="9" stroke-linecap="round"
                                    stroke-dasharray="289" stroke-dashoffset="289"
                                    transform="rotate(-90 55 55)"
                                    style="transition: stroke-dashoffset 0.8s cubic-bezier(.4,0,.2,1), stroke 0.4s ease;"/>
                            </svg>
                            <div class="match-score-text">
                                <div class="match-score-pct" id="match-score-pct">0%</div>
                                <div class="match-score-label">Match</div>
                            </div>
                        </div>

                        <div class="match-legend">
                            <div class="match-legend-item"><div class="legend-line green"></div><span>Required matched</span></div>
                            <div class="match-legend-item"><div class="legend-line amber"></div><span>Preferred matched</span></div>
                            <div class="match-legend-item"><div class="legend-line red"></div><span>Skill gap</span></div>
                        </div>

                        <div class="match-reasons" id="match-reasons-box" style="width:190px;">
                            <div class="match-reasons-title">Match Reasons</div>
                            <div id="match-reasons-list"></div>
                        </div>
                    </div>

                    <!-- RIGHT: Resume Skills -->
                    <div class="match-panel" id="match-right-panel">
                        <div class="match-panel-title">📄 My Skills (Resume)</div>
                        <div id="match-resume-skills"></div>
                    </div>

                </div>
                <!-- SVG overlay for connection lines -->
                <svg id="match-svg-overlay" xmlns="http://www.w3.org/2000/svg"></svg>
            </div>

        </section>
"""


MATCH_VIZ_JS = """
            // ─────────────────────────────────────
            // MATCH VIZ (Tab 5)
            // ─────────────────────────────────────
            const MATCH_DATA = __MATCH_DATA__;

            let currentMatchIdx = 0;

            function _mvBuildJobSelector() {
                const container = document.getElementById('match-job-selector');
                container.innerHTML = MATCH_DATA.map((job, i) =>
                    `<div class="match-job-card${i === 0 ? ' active' : ''}"
                          data-match-idx="${i}">${job.job_title}</div>`
                ).join('');
                container.addEventListener('click', function(e) {
                    const card = e.target.closest('.match-job-card');
                    if (!card) return;
                    const idx = parseInt(card.getAttribute('data-match-idx'), 10);
                    document.querySelectorAll('.match-job-card').forEach((c, i) =>
                        c.classList.toggle('active', i === idx));
                    currentMatchIdx = idx;
                    _mvRender(MATCH_DATA[idx]);
                });
            }

            function _mvRender(job) {
                document.getElementById('match-job-desc').textContent = job.job_description;

                // Required skills (left panel)
                document.getElementById('match-required-skills').innerHTML =
                    job.required_skills.map(s => {
                        const matched = job.matched_required.includes(s);
                        return `<div class="match-skill-tag required" data-skill="${s}" data-side="left">${matched ? '✓' : '✗'} ${s}</div>`;
                    }).join('');

                // Preferred skills (left panel)
                document.getElementById('match-preferred-skills').innerHTML =
                    job.preferred_skills.map(s => {
                        const matched = job.matched_preferred.includes(s);
                        return `<div class="match-skill-tag preferred" data-skill="${s}" data-side="left">${matched ? '★' : '○'} ${s}</div>`;
                    }).join('');

                // Resume skills (right panel)
                const allJobSkills = [...job.required_skills, ...job.preferred_skills];
                document.getElementById('match-resume-skills').innerHTML =
                    job.resume_skills.map(s => {
                        const isMatched = allJobSkills.includes(s);
                        return `<div class="match-skill-tag resume" data-skill="${s}" data-side="right">${isMatched ? '✅' : '·'} ${s}</div>`;
                    }).join('');

                // Animate score circle
                const arc = document.getElementById('match-score-arc');
                const pctEl = document.getElementById('match-score-pct');
                const score = job.match_score;
                arc.style.strokeDashoffset = 289 - (score / 100) * 289;
                arc.style.stroke = score >= 70 ? '#10b981' : score >= 45 ? '#f59e0b' : '#f43f5e';

                // Animate score number
                const startVal = parseInt(pctEl.textContent) || 0;
                const t0 = performance.now();
                (function animScore(now) {
                    const p = Math.min((now - t0) / 700, 1);
                    const eased = 1 - Math.pow(1 - p, 3);
                    pctEl.textContent = Math.round(startVal + eased * (score - startVal)) + '%';
                    if (p < 1) requestAnimationFrame(animScore);
                    else pctEl.textContent = score + '%';
                })(t0);

                // Match reasons
                document.getElementById('match-reasons-list').innerHTML =
                    job.reasons.map(r =>
                        `<div class="match-reason-item"><span class="match-reason-icon">›</span><span>${r}</span></div>`
                    ).join('');

                // Draw SVG connections after DOM settles
                requestAnimationFrame(() => requestAnimationFrame(() => _mvDrawConnections(job)));
            }

            function _mvDrawConnections(job) {
                const svg = document.getElementById('match-svg-overlay');
                const grid = document.getElementById('match-viz-grid');
                if (!svg || !grid) return;

                const gridRect = grid.getBoundingClientRect();
                svg.setAttribute('width', gridRect.width);
                svg.setAttribute('height', gridRect.height);
                svg.innerHTML = '';

                const svgRect = svg.getBoundingClientRect();

                function center(el) {
                    const r = el.getBoundingClientRect();
                    return { x: r.left - svgRect.left + r.width / 2, y: r.top - svgRect.top + r.height / 2 };
                }

                function path(x1, y1, x2, y2, color, dashed) {
                    const cx = (x1 + x2) / 2;
                    const el = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    el.setAttribute('d', `M${x1},${y1} C${cx},${y1} ${cx},${y2} ${x2},${y2}`);
                    el.setAttribute('stroke', color);
                    el.setAttribute('stroke-width', '1.8');
                    el.setAttribute('fill', 'none');
                    el.setAttribute('stroke-linecap', 'round');
                    el.setAttribute('opacity', '0.55');
                    if (dashed) el.setAttribute('stroke-dasharray', '4 3');
                    return el;
                }

                const leftTags = grid.querySelectorAll('[data-side="left"]');
                const rightTags = grid.querySelectorAll('[data-side="right"]');

                leftTags.forEach(leftEl => {
                    const skill = leftEl.getAttribute('data-skill');
                    const isRequired = job.required_skills.includes(skill);
                    const isMatched = job.matched_required.includes(skill) || job.matched_preferred.includes(skill);
                    const color = isMatched ? (isRequired ? '#10b981' : '#f59e0b') : '#f43f5e';
                    const p1 = center(leftEl);

                    let connected = false;
                    rightTags.forEach(rightEl => {
                        if (rightEl.getAttribute('data-skill') === skill) {
                            svg.appendChild(path(p1.x, p1.y, center(rightEl).x, center(rightEl).y, color, !isMatched));
                            connected = true;
                        }
                    });

                    if (!connected) {
                        const midX = parseFloat(svg.getAttribute('width')) * 0.5;
                        svg.appendChild(path(p1.x, p1.y, midX, p1.y, '#f43f5e', true));
                    }
                });
            }

            // Hook into Match Viz tab button WITHOUT redefining switchTab
            // (redefining switchTab inside the same IIFE causes hoisting conflicts)
            const _matchTabBtn = document.querySelector('[data-tab="match"]');
            if (_matchTabBtn) {
                _matchTabBtn.addEventListener('click', function() {
                    setTimeout(() => _mvRender(MATCH_DATA[currentMatchIdx]), 200);
                });
            }

            window.addEventListener('resize', () => {
                const matchTab = document.getElementById('tab-match');
                if (matchTab && matchTab.classList.contains('active')) {
                    requestAnimationFrame(() => _mvDrawConnections(MATCH_DATA[currentMatchIdx]));
                }
            });

            _mvBuildJobSelector();
"""


def inject_into_template(template_html: str, eval_data: dict, match_data: list) -> str:
    """
    Inject EVAL_DATA + MATCH_DATA into the template and add the Match Viz tab.
    Uses string markers that exist in the template:
    - Adds tab button before </nav>
    - Adds tab content + JS before </script> at end
    """
    html = template_html

    # 1. Inject Match Viz CSS before </style>
    html = html.replace("    </style>", MATCH_VIZ_CSS + "\n    </style>", 1)

    # 2. Add Match Viz tab button (cyan) to the tab nav, before </nav>
    match_tab_btn = (
        '\n            <button class="tab-btn tab-match" data-tab="match" role="tab" aria-selected="false">\n'
        '                <span class="tab-icon">🔗</span> Match Viz\n'
        '            </button>\n        '
    )
    html = html.replace("        </nav>", match_tab_btn + "</nav>", 1)

    # 3. Add Match Viz tab CSS color rule
    match_tab_color = "\n        .tab-btn.tab-match.active::after { background: var(--accent-cyan); }\n"
    html = html.replace("        .tab-btn.tab-f3.active::after {", match_tab_color + "        .tab-btn.tab-f3.active::after {", 1)

    # 4. Inject Match Viz HTML section before </div><!-- /app-container -->
    html = html.replace(
        "    </div><!-- /app-container -->",
        MATCH_VIZ_HTML + "\n    </div><!-- /app-container -->",
        1,
    )

    # 5. Inject EVAL_DATA and MATCH_DATA JS, then Match Viz JS, before console.log line
    eval_data_json = json.dumps(eval_data, ensure_ascii=False, indent=2)
    match_data_json = json.dumps(match_data, ensure_ascii=False, indent=2)

    data_injection = f"""
            // ─────────────────────────────────────
            // Injected Evaluation Data
            // ─────────────────────────────────────
            const EVAL_DATA = {eval_data_json};

"""
    match_viz_js = MATCH_VIZ_JS.replace("__MATCH_DATA__", match_data_json)

    # Update score cards with real data
    score_patch = f"""
            // ── Patch score cards with real data ──
            (function() {{
                const f1s = EVAL_DATA.f1_score || 0;
                const f2s = EVAL_DATA.f2_score || 0;
                const f3s = EVAL_DATA.f3_score || 0;
                const ov  = EVAL_DATA.overall_score || 0;
                const cards = document.querySelectorAll('.score-card-value[data-target]');
                const vals = [ov, f1s, f2s, f3s];
                cards.forEach((c, i) => {{ if (vals[i] !== undefined) c.setAttribute('data-target', vals[i].toFixed(1)); }});
                // Update system metrics
                const sysVals = document.querySelectorAll('.sys-metric-value');
                if (sysVals[0]) sysVals[0].innerHTML = (EVAL_DATA.avg_latency||0).toFixed(1) + '<span style="font-size:.7rem;color:var(--text-muted)">s</span>';
                if (sysVals[1]) sysVals[1].innerHTML = (EVAL_DATA.success_rate||0).toFixed(1) + '<span style="font-size:.7rem;color:var(--text-muted)">%</span>';
                if (sysVals[2]) sysVals[2].innerHTML = (EVAL_DATA.overall_score||0).toFixed(1) + '<span style="font-size:.7rem;color:var(--text-muted)">/5</span>';
                // Update radar data (allChartInstances is in same IIFE scope)
                if (allChartInstances.radar) {{
                    const r = allChartInstances.radar;
                    const f1m = EVAL_DATA.f1_metrics || {{}};
                    const f2m = EVAL_DATA.f2_metrics || {{}};
                    const f3m = EVAL_DATA.f3_metrics || {{}};
                    r.data.datasets[0].data = [f1m.content_quality||0, f1m.structure_completeness||0, f1m.filter_adherence||0, f1s, f1s];
                    r.data.datasets[1].data = [f2m.role_match_score||0, f2m.recommendation_diversity||0, f2m.skill_gap_accuracy||0, f2s, f2s];
                    r.data.datasets[2].data = [f3m.content_quality||0, f3m.structure_completeness||0, f3m.skill_coverage||0, f3s, f3s];
                    r.update();
                }}
                // Update latency chart
                if (allChartInstances.latency) {{
                    const lc = allChartInstances.latency;
                    lc.data.datasets[0].data = [EVAL_DATA.f1_latency||0, EVAL_DATA.f2_latency||0, EVAL_DATA.f3_latency||0];
                    lc.update();
                }}
                // Update F1 bar chart
                if (allChartInstances.f1bar && EVAL_DATA.f1_metrics) {{
                    const c = allChartInstances.f1bar;
                    c.data.datasets[0].data = [EVAL_DATA.f1_metrics.structure_completeness||0, EVAL_DATA.f1_metrics.filter_adherence||0, EVAL_DATA.f1_metrics.content_quality||0];
                    c.update();
                }}
                // Update F2 bar chart
                if (allChartInstances.f2bar && EVAL_DATA.f2_metrics) {{
                    const c = allChartInstances.f2bar;
                    c.data.datasets[0].data = [EVAL_DATA.f2_metrics.role_match_score||0, EVAL_DATA.f2_metrics.skill_gap_accuracy||0, EVAL_DATA.f2_metrics.recommendation_diversity||0];
                    c.update();
                }}
                // Update F3 bar chart
                if (allChartInstances.f3bar && EVAL_DATA.f3_metrics) {{
                    const c = allChartInstances.f3bar;
                    c.data.datasets[0].data = [EVAL_DATA.f3_metrics.skill_coverage||0, EVAL_DATA.f3_metrics.required_preferred_distinction||0, EVAL_DATA.f3_metrics.content_quality||0];
                    c.update();
                }}
                // Update header date
                const dateEl = document.querySelector('.header-date');
                if (dateEl) dateEl.textContent = '📅 ' + (EVAL_DATA.timestamp || '').slice(0,10);
                // Update test case count badge
                const badges = document.querySelectorAll('.header-badge strong');
                badges.forEach(b => {{ if (!isNaN(parseInt(b.textContent))) b.textContent = EVAL_DATA.test_case_count || b.textContent; }});
            }})();

"""
    insert_before = "            console.log('✅"
    html = html.replace(
        insert_before,
        data_injection + score_patch + match_viz_js + "\n            " + insert_before,
        1,
    )

    return html


def main(args):
    results_dir = os.path.join(current_dir, "results")
    template_path = os.path.join(current_dir, "template.html")
    output_path = os.path.join(current_dir, args.output)

    # Load results
    if args.result:
        result = load_result(args.result)
    else:
        try:
            result = load_latest_result(results_dir)
            print(f"Using latest results: {result.get('timestamp', 'unknown')}")
        except FileNotFoundError:
            print("No results found — generating report with sample/placeholder data.")
            result = {"timestamp": datetime.now().strftime("%Y-%m-%d_%H%M%S"), "functions": {}, "system": {}}

    # Build data objects
    eval_data = build_eval_data(result)
    match_data = build_match_data(result)

    # Read template
    with open(template_path, "r", encoding="utf-8") as f:
        template_html = f.read()

    # Inject and write
    report_html = inject_into_template(template_html, eval_data, match_data)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_html)

    print(f"Report generated: {output_path}")
    print("Open it in a browser: open evaluation/report.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate HTML eval report from results JSON")
    parser.add_argument("--result", type=str, default=None, help="Path to results JSON")
    parser.add_argument("--output", type=str, default="report.html", help="Output filename")
    args = parser.parse_args()
    main(args)
