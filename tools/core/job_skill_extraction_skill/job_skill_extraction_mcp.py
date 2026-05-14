"""
Job Skill Extraction MCP Server

This module exposes deterministic job skill extraction utilities as MCP tools.
It normalizes job titles, required skills, preferred skills, tool skills,
experience requirements, and education requirements from job descriptions.
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Tuple

from mcp.server.fastmcp import FastMCP

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
sys.path.append(project_root)
sys.path.append(current_dir)


mcp = FastMCP("job_skill_extraction_skill")


SkillSpec = Dict[str, Any]


ROLE_TAXONOMY: Dict[str, List[str]] = {
    "AI/ML Engineer": [
        "machine learning engineer",
        "ml engineer",
        "ai engineer",
        "algorithm engineer",
        "deep learning engineer",
        "computer vision engineer",
        "nlp engineer",
        "llm engineer",
        "算法工程师",
        "机器学习工程师",
        "人工智能工程师",
    ],
    "Data Scientist": [
        "data scientist",
        "applied scientist",
        "research scientist",
        "quantitative researcher",
        "数据科学家",
        "数据挖掘",
    ],
    "Data Analyst/BI": [
        "data analyst",
        "business analyst",
        "bi analyst",
        "analytics engineer",
        "数据分析",
        "商业分析",
        "BI",
    ],
    "Data Engineer": [
        "data engineer",
        "etl engineer",
        "big data engineer",
        "analytics platform",
        "数据工程师",
        "大数据工程师",
    ],
    "Backend Engineer": [
        "backend engineer",
        "back-end engineer",
        "server engineer",
        "java engineer",
        "go engineer",
        "后端",
        "服务端",
    ],
    "Frontend Engineer": [
        "frontend engineer",
        "front-end engineer",
        "web engineer",
        "react engineer",
        "前端",
    ],
    "Full-stack Engineer": [
        "full stack",
        "full-stack",
        "全栈",
    ],
    "Product Manager": [
        "product manager",
        "product owner",
        "technical product manager",
        "产品经理",
    ],
    "DevOps/SRE": [
        "devops",
        "site reliability",
        "sre",
        "platform engineer",
        "infrastructure engineer",
        "运维",
        "平台工程",
    ],
    "Security Engineer": [
        "security engineer",
        "cybersecurity",
        "application security",
        "安全工程师",
        "网络安全",
    ],
    "Software Engineer": [
        "software engineer",
        "software developer",
        "application engineer",
        "软件工程师",
        "开发工程师",
    ],
}


SKILL_TAXONOMY: Dict[str, SkillSpec] = {
    "Python": {"category": "programming_language", "aliases": ["python", "py"]},
    "Java": {"category": "programming_language", "aliases": ["java"]},
    "JavaScript": {"category": "programming_language", "aliases": ["javascript", "js"]},
    "TypeScript": {"category": "programming_language", "aliases": ["typescript", "ts"]},
    "Go": {"category": "programming_language", "aliases": ["golang", "go language", "go开发"]},
    "C++": {"category": "programming_language", "aliases": ["c++", "cpp"]},
    "SQL": {"category": "data_query", "aliases": ["sql", "structured query language"]},
    "R": {"category": "programming_language", "aliases": ["r language", "r语言"]},
    "Scala": {"category": "programming_language", "aliases": ["scala"]},
    "Bash": {"category": "programming_language", "aliases": ["bash", "shell scripting", "shell脚本"]},
    "Machine Learning": {"category": "ml_ai", "aliases": ["machine learning", "ml", "机器学习"]},
    "Deep Learning": {"category": "ml_ai", "aliases": ["deep learning", "dl", "深度学习"]},
    "Large Language Models": {"category": "ml_ai", "aliases": ["llm", "llms", "large language model", "large language models", "大语言模型"]},
    "Natural Language Processing": {"category": "ml_ai", "aliases": ["nlp", "natural language processing", "自然语言处理"]},
    "Computer Vision": {"category": "ml_ai", "aliases": ["computer vision", "cv", "计算机视觉"]},
    "Recommendation Systems": {"category": "ml_ai", "aliases": ["recommendation system", "recommender system", "推荐系统"]},
    "A/B Testing": {"category": "analytics_method", "aliases": ["a/b testing", "ab testing", "a/b test", "ab test", "实验设计"]},
    "Statistics": {"category": "analytics_method", "aliases": ["statistics", "statistical analysis", "统计", "统计学"]},
    "Data Modeling": {"category": "data_engineering", "aliases": ["data modeling", "数据建模"]},
    "ETL": {"category": "data_engineering", "aliases": ["etl", "elt", "data pipeline", "data pipelines", "数据管道"]},
    "Data Warehousing": {"category": "data_engineering", "aliases": ["data warehouse", "data warehousing", "数仓", "数据仓库"]},
    "Spark": {"category": "data_engineering", "aliases": ["spark", "apache spark", "pyspark"]},
    "Hadoop": {"category": "data_engineering", "aliases": ["hadoop", "hive", "hdfs"]},
    "Kafka": {"category": "data_engineering", "aliases": ["kafka", "apache kafka"]},
    "Airflow": {"category": "data_engineering", "aliases": ["airflow", "apache airflow"]},
    "TensorFlow": {"category": "ml_tool", "aliases": ["tensorflow", "tf"]},
    "PyTorch": {"category": "ml_tool", "aliases": ["pytorch", "torch"]},
    "Scikit-learn": {"category": "ml_tool", "aliases": ["scikit-learn", "sklearn"]},
    "Hugging Face": {"category": "ml_tool", "aliases": ["hugging face", "huggingface", "transformers"]},
    "LangChain": {"category": "ml_tool", "aliases": ["langchain"]},
    "LlamaIndex": {"category": "ml_tool", "aliases": ["llamaindex", "llama index"]},
    "Prompt Engineering": {"category": "ml_ai", "aliases": ["prompt engineering", "prompt design", "提示词工程"]},
    "RAG": {"category": "ml_ai", "aliases": ["rag", "retrieval augmented generation", "检索增强生成"]},
    "MLOps": {"category": "ml_tool", "aliases": ["mlops", "model deployment", "模型部署"]},
    "Docker": {"category": "devops_tool", "aliases": ["docker", "containerization", "容器化"]},
    "Kubernetes": {"category": "devops_tool", "aliases": ["kubernetes", "k8s"]},
    "Linux": {"category": "operating_system", "aliases": ["linux", "unix"]},
    "Git": {"category": "dev_tool", "aliases": ["git", "github", "gitlab"]},
    "CI/CD": {"category": "devops_tool", "aliases": ["ci/cd", "cicd", "continuous integration", "continuous delivery"]},
    "AWS": {"category": "cloud_platform", "aliases": ["aws", "amazon web services"]},
    "Azure": {"category": "cloud_platform", "aliases": ["azure", "microsoft azure"]},
    "Google Cloud": {"category": "cloud_platform", "aliases": ["gcp", "google cloud"]},
    "Aliyun": {"category": "cloud_platform", "aliases": ["aliyun", "alibaba cloud", "阿里云"]},
    "MySQL": {"category": "database", "aliases": ["mysql"]},
    "PostgreSQL": {"category": "database", "aliases": ["postgresql", "postgres"]},
    "MongoDB": {"category": "database", "aliases": ["mongodb", "mongo"]},
    "Redis": {"category": "database", "aliases": ["redis"]},
    "Elasticsearch": {"category": "database", "aliases": ["elasticsearch", "elastic search", "es"]},
    "React": {"category": "frontend_framework", "aliases": ["react", "react.js", "reactjs"]},
    "Vue": {"category": "frontend_framework", "aliases": ["vue", "vue.js", "vuejs"]},
    "Node.js": {"category": "backend_framework", "aliases": ["node.js", "nodejs", "node"]},
    "Django": {"category": "backend_framework", "aliases": ["django"]},
    "Flask": {"category": "backend_framework", "aliases": ["flask"]},
    "FastAPI": {"category": "backend_framework", "aliases": ["fastapi"]},
    "Spring Boot": {"category": "backend_framework", "aliases": ["spring boot", "spring"]},
    "REST APIs": {"category": "software_engineering", "aliases": ["rest api", "restful", "rest apis", "api development"]},
    "Microservices": {"category": "software_engineering", "aliases": ["microservices", "microservice", "微服务"]},
    "System Design": {"category": "software_engineering", "aliases": ["system design", "distributed systems", "系统设计", "分布式系统"]},
    "Agile": {"category": "methodology", "aliases": ["agile", "scrum", "kanban"]},
    "Tableau": {"category": "bi_tool", "aliases": ["tableau"]},
    "Power BI": {"category": "bi_tool", "aliases": ["power bi", "powerbi"]},
    "Excel": {"category": "bi_tool", "aliases": ["excel", "spreadsheet"]},
    "Communication": {"category": "soft_skill", "aliases": ["communication", "communicate", "沟通"]},
    "Collaboration": {"category": "soft_skill", "aliases": ["collaboration", "cross-functional", "teamwork", "协作", "团队合作"]},
    "Problem Solving": {"category": "soft_skill", "aliases": ["problem solving", "analytical thinking", "解决问题"]},
    "Stakeholder Management": {"category": "soft_skill", "aliases": ["stakeholder management", "stakeholders", "利益相关者"]},
    "Project Management": {"category": "soft_skill", "aliases": ["project management", "项目管理"]},
    "Financial Domain Knowledge": {"category": "domain_knowledge", "aliases": ["finance", "financial services", "fintech", "金融"]},
    "E-commerce Domain Knowledge": {"category": "domain_knowledge", "aliases": ["e-commerce", "ecommerce", "电商"]},
    "Healthcare Domain Knowledge": {"category": "domain_knowledge", "aliases": ["healthcare", "medical", "医疗"]},
}


ROLE_SKILL_PROFILES: Dict[str, Dict[str, Any]] = {
    "Machine Learning Engineer": {
        "aliases": ["机器学习工程师", "machine learning engineer", "ml engineer", "算法工程师"],
        "normalized_role_category": "AI/ML Engineer",
        "required": ["Python", "Machine Learning", "Statistics", "PyTorch", "TensorFlow", "SQL", "Scikit-learn", "Git"],
        "preferred": ["Docker", "Kubernetes", "MLOps", "Spark", "Cloud Platform", "Model Deployment"],
        "tools": ["PyTorch", "TensorFlow", "Scikit-learn", "Git", "Linux", "Docker"],
        "experience": ["Hands-on model training, evaluation, feature engineering, and experiment tracking."],
        "education": ["Computer science, statistics, mathematics, or related quantitative background is commonly expected."],
    },
    "Big Data Engineer": {
        "aliases": ["大数据开发工程师", "大数据工程师", "big data engineer", "data engineer"],
        "normalized_role_category": "Data Engineer",
        "required": ["Java", "Python", "SQL", "Hadoop", "Spark", "Flink", "Linux", "Git"],
        "preferred": ["Kafka", "Hive", "HBase", "ClickHouse", "Scala", "Data Warehousing"],
        "tools": ["Spark", "Flink", "Hadoop", "Kafka", "Hive", "Git", "Linux"],
        "experience": ["Distributed data processing, batch/stream pipelines, data warehouse modeling, and performance tuning."],
        "education": ["Computer science, software engineering, data engineering, or related background is commonly expected."],
    },
    "LLM Engineer": {
        "aliases": ["大模型算法工程师", "llm engineer", "large language model engineer", "大模型工程师"],
        "normalized_role_category": "AI/ML Engineer",
        "required": ["Python", "PyTorch", "Large Language Models", "Natural Language Processing", "Transformer Architecture", "Hugging Face"],
        "preferred": ["LoRA", "QLoRA", "RLHF", "RAG", "vLLM", "Distributed Training", "CUDA", "MLOps"],
        "tools": ["PyTorch", "Hugging Face", "CUDA", "Git", "Linux", "vLLM"],
        "experience": ["LLM fine-tuning, prompt/data pipeline construction, model evaluation, and inference optimization."],
        "education": ["Machine learning, NLP, computer science, or related research/engineering background is commonly expected."],
    },
    "Data Analyst": {
        "aliases": ["数据分析师", "data analyst", "数据分析"],
        "normalized_role_category": "Data Analyst/BI",
        "required": ["SQL", "Python", "Excel", "Statistics", "Data Visualization", "Communication"],
        "preferred": ["Tableau", "Power BI", "A/B Testing", "Machine Learning Basics", "Business Domain Knowledge"],
        "tools": ["SQL", "Python", "Excel", "Tableau", "Power BI"],
        "experience": ["Data cleaning, dashboarding, metric analysis, A/B testing, and business insight communication."],
        "education": ["Statistics, mathematics, economics, computer science, business analytics, or related background is common."],
    },
    "AI Product Manager": {
        "aliases": ["ai产品经理", "ai 产品经理", "ai product manager", "人工智能产品经理"],
        "normalized_role_category": "Product Manager",
        "required": ["Product Planning", "Requirement Analysis", "Data Analysis", "AI Fundamentals", "Communication", "Stakeholder Management"],
        "preferred": ["SQL", "Python Basics", "Machine Learning Understanding", "User Research", "Experiment Design"],
        "tools": ["Axure", "SQL", "Excel", "JIRA", "Figma"],
        "experience": ["AI product discovery, requirement definition, metric design, user research, and cross-functional delivery."],
        "education": ["Product, business, computer science, data science, or domain-specific background is commonly useful."],
    },
}


REQUIRED_CUES = [
    "required",
    "requirement",
    "must",
    "need to have",
    "minimum",
    "proficient",
    "strong experience",
    "hands-on",
    "responsibilities",
    "qualifications",
    "任职要求",
    "岗位要求",
    "必须",
    "需要",
    "熟悉",
    "精通",
    "掌握",
    "具备",
]

PREFERRED_CUES = [
    "preferred",
    "nice to have",
    "bonus",
    "plus",
    "good to have",
    "preferred qualifications",
    "加分",
    "优先",
    "更佳",
    "最好",
]

EDUCATION_PATTERNS = [
    (r"\b(ph\.?d|doctorate|doctoral)\b", "PhD"),
    (r"\b(master'?s?|msc|m\.s\.)\b", "Master"),
    (r"\b(bachelor'?s?|bs|ba|b\.s\.|b\.a\.)\b", "Bachelor"),
    (r"\b(associate degree)\b", "Associate"),
    (r"(博士)", "PhD"),
    (r"(硕士|研究生)", "Master"),
    (r"(本科|学士)", "Bachelor"),
    (r"(大专|专科)", "Associate"),
]

EXPERIENCE_PATTERNS = [
    r"(\d+)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:relevant\s+)?(?:work\s+)?experience",
    r"(\d+)\s*\+?\s*(?:years?|yrs?)",
    r"(\d+)\s*年(?:以上)?(?:相关)?(?:工作)?经验",
]


def _load_custom_taxonomy(skill_taxonomy_json: str) -> Dict[str, SkillSpec]:
    if not skill_taxonomy_json.strip():
        return {}

    try:
        raw = json.loads(skill_taxonomy_json)
    except json.JSONDecodeError:
        return {}

    custom: Dict[str, SkillSpec] = {}
    if isinstance(raw, dict):
        items = raw.items()
    elif isinstance(raw, list):
        items = ((item.get("name"), item) for item in raw if isinstance(item, dict))
    else:
        return {}

    for name, spec in items:
        if not name:
            continue
        if isinstance(spec, list):
            aliases = spec
            category = "custom"
        elif isinstance(spec, dict):
            aliases = spec.get("aliases", [])
            category = spec.get("category", "custom")
        else:
            aliases = [str(spec)]
            category = "custom"
        custom[str(name)] = {
            "category": category,
            "aliases": [str(alias) for alias in aliases] + [str(name)],
        }
    return custom


def _extract_json_object(text: str) -> Dict[str, Any]:
    """Parse a JSON object from a model response."""
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in LLM response.")

    candidate = text[start:end + 1]
    try:
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    try:
        from json_repair import repair_json

        repaired = repair_json(candidate)
        parsed = json.loads(repaired)
        if isinstance(parsed, dict):
            return parsed
    except Exception as exc:
        raise ValueError(f"Could not parse JSON object from LLM response: {exc}") from exc

    raise ValueError("LLM response JSON was not an object.")


async def _structure_job_input_with_llm(raw_input: str) -> Dict[str, Any]:
    """Use the configured DeepSeek-compatible API to structure loose job text."""
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv()

    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY is not configured.")

    client = OpenAI(api_key=api_key, base_url=base_url)
    system_prompt = """
You convert loose job-posting text into a strict JSON object for deterministic
skill extraction.

Return only JSON. Do not add markdown, comments, or explanation.

Schema:
{
  "job_title": "string, unknown if missing",
  "job_description": "string, preserve all JD requirement content",
  "company": "string, unknown if missing",
  "industry": "string, unknown if missing",
  "company_type": "string, unknown if missing",
  "location": "string, unknown if missing",
  "source_url": "string, unknown if missing",
  "normalization_notes": ["short notes about inferred or missing fields"]
}

Rules:
- Do not invent skills, years, degrees, companies, or URLs.
- If a field is absent, use "unknown".
- Keep the original requirement language in job_description.
- If the input is already structured, map fields directly.
"""
    user_prompt = f"Loose job input:\n{raw_input}"
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0,
    )
    content = response.choices[0].message.content or ""
    structured = _extract_json_object(content)

    normalized: Dict[str, Any] = {
        "job_title": str(structured.get("job_title") or "unknown"),
        "job_description": str(structured.get("job_description") or raw_input or ""),
        "company": str(structured.get("company") or "unknown"),
        "industry": str(structured.get("industry") or "unknown"),
        "company_type": str(structured.get("company_type") or "unknown"),
        "location": str(structured.get("location") or "unknown"),
        "source_url": str(structured.get("source_url") or "unknown"),
        "normalization_notes": structured.get("normalization_notes", []),
    }
    if not isinstance(normalized["normalization_notes"], list):
        normalized["normalization_notes"] = [str(normalized["normalization_notes"])]
    return normalized


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _split_evidence_units(text: str) -> List[str]:
    rough_units = re.split(r"[\n\r]+|(?<=[。！？.!?;；])\s+|[•·]\s*", text or "")
    units = [_normalize_whitespace(unit.strip(" -\t")) for unit in rough_units]
    return [unit for unit in units if unit]


def _contains_preferred_cue(text: str) -> bool:
    lowered = text.lower()
    return any(cue.lower() in lowered for cue in PREFERRED_CUES)


def _contains_required_cue(text: str) -> bool:
    lowered = text.lower()
    return any(cue.lower() in lowered for cue in REQUIRED_CUES)


def _alias_found(alias: str, text: str) -> bool:
    if not alias:
        return False

    alias_lower = alias.lower()
    text_lower = text.lower()

    has_cjk = bool(re.search(r"[\u4e00-\u9fff]", alias))
    if has_cjk:
        return alias_lower in text_lower

    escaped = re.escape(alias_lower)
    pattern = rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#])"
    return re.search(pattern, text_lower) is not None


def _find_evidence(alias_list: Iterable[str], evidence_units: List[str], full_text: str) -> Tuple[List[str], List[str]]:
    matched_aliases: List[str] = []
    evidence: List[str] = []

    for alias in alias_list:
        if _alias_found(alias, full_text):
            matched_aliases.append(alias)
            for unit in evidence_units:
                if _alias_found(alias, unit) and unit not in evidence:
                    evidence.append(unit)
                    break

    return matched_aliases, evidence[:3]


def _classify_requirement_level(evidence: List[str], matched_aliases: List[str] | None = None) -> str:
    aliases = matched_aliases or []
    for item in evidence:
        lowered = item.lower()
        preferred_positions = [
            lowered.find(cue.lower())
            for cue in PREFERRED_CUES
            if cue.lower() in lowered
        ]
        required_positions = [
            lowered.find(cue.lower())
            for cue in REQUIRED_CUES
            if cue.lower() in lowered
        ]

        for alias in aliases:
            alias_lower = alias.lower()
            alias_pos = lowered.find(alias_lower)
            if alias_pos == -1:
                continue

            nearest_preferred = max((pos for pos in preferred_positions if pos <= alias_pos), default=-1)
            nearest_required = max((pos for pos in required_positions if pos <= alias_pos), default=-1)

            if nearest_preferred >= 0 and nearest_preferred >= nearest_required:
                return "preferred"
            if nearest_required >= 0:
                return "required"

    if any(_contains_preferred_cue(item) for item in evidence) and not any(_contains_required_cue(item) for item in evidence):
        return "preferred"
    if any(_contains_required_cue(item) for item in evidence):
        return "required"
    if any(_contains_preferred_cue(item) for item in evidence):
        return "preferred"
    return "mentioned"


def _confidence(requirement_level: str, evidence: List[str], alias_count: int) -> float:
    base = 0.62
    if requirement_level == "required":
        base += 0.18
    elif requirement_level == "preferred":
        base += 0.12
    if evidence:
        base += 0.08
    if alias_count > 1:
        base += 0.05
    return round(min(base, 0.95), 2)


def _merge_unique(items: Iterable[str]) -> List[str]:
    seen = set()
    result = []
    for item in items:
        if not item:
            continue
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _detect_role_category(job_title: str, job_description: str) -> Dict[str, Any]:
    title = job_title or ""
    full_text = f"{job_title}\n{job_description}"
    scores: Dict[str, int] = {}
    matched: Dict[str, List[str]] = {}

    for role, aliases in ROLE_TAXONOMY.items():
        score = 0
        role_matches = []
        for alias in aliases:
            if _alias_found(alias, title):
                score += 3
                role_matches.append(alias)
            elif _alias_found(alias, full_text):
                score += 1
                role_matches.append(alias)
        if score:
            scores[role] = score
            matched[role] = _merge_unique(role_matches)

    if not scores:
        return {"normalized_role_category": "unknown", "confidence": 0.0, "matched_aliases": []}

    role = max(scores, key=scores.get)
    confidence = min(0.55 + scores[role] * 0.1, 0.95)
    return {
        "normalized_role_category": role,
        "confidence": round(confidence, 2),
        "matched_aliases": matched.get(role, []),
    }


def _detect_seniority(job_title: str, job_description: str) -> Dict[str, Any]:
    text = f"{job_title}\n{job_description}".lower()
    seniority_rules = [
        ("internship", ["intern", "internship", "实习"]),
        ("entry_level", ["new grad", "graduate", "campus", "entry level", "应届", "校招"]),
        ("junior", ["junior", "初级"]),
        ("senior", ["senior", "sr.", "高级", "资深"]),
        ("lead", ["lead", "principal", "staff", "tech lead", "专家", "负责人"]),
        ("manager", ["manager", "management", "主管", "经理"]),
        ("mid_level", ["mid-level", "mid level", "中级"]),
    ]

    for label, aliases in seniority_rules:
        for alias in aliases:
            if alias in text:
                return {"seniority": label, "evidence": alias}
    return {"seniority": "unknown", "evidence": ""}


def _find_role_profile(role_query: str) -> Tuple[str, Dict[str, Any] | None, List[str]]:
    text = (role_query or "").lower()
    matched_aliases: List[str] = []
    best_name = ""
    best_profile = None
    best_score = 0

    for role_name, profile in ROLE_SKILL_PROFILES.items():
        score = 0
        role_matches = []
        for alias in profile.get("aliases", []):
            alias_lower = str(alias).lower()
            if alias_lower and alias_lower in text:
                score += len(alias_lower)
                role_matches.append(str(alias))
        if score > best_score:
            best_name = role_name
            best_profile = profile
            matched_aliases = role_matches
            best_score = score

    return best_name, best_profile, matched_aliases


def _extract_experience(job_description: str) -> List[Dict[str, Any]]:
    results = []
    for pattern in EXPERIENCE_PATTERNS:
        for match in re.finditer(pattern, job_description or "", flags=re.IGNORECASE):
            evidence = _normalize_whitespace(match.group(0))
            years = int(match.group(1))
            results.append({
                "minimum_years": years,
                "requirement": evidence,
                "evidence": evidence,
            })

    if re.search(r"\b(new grad|graduate|entry level)\b|应届|校招", job_description or "", flags=re.IGNORECASE):
        results.append({
            "minimum_years": 0,
            "requirement": "entry level or new graduate accepted",
            "evidence": "new graduate / entry-level signal found",
        })

    unique = []
    seen = set()
    for item in results:
        key = (item["minimum_years"], item["requirement"].lower())
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _extract_education(job_description: str) -> List[Dict[str, Any]]:
    results = []
    for pattern, degree in EDUCATION_PATTERNS:
        for match in re.finditer(pattern, job_description or "", flags=re.IGNORECASE):
            evidence = _normalize_whitespace(match.group(0))
            results.append({
                "degree": degree,
                "requirement": evidence,
                "evidence": evidence,
            })

    seen = set()
    unique = []
    for item in results:
        if item["degree"] in seen:
            continue
        seen.add(item["degree"])
        unique.append(item)
    return unique


def _extract_skills(job_description: str, skill_taxonomy_json: str = "") -> List[Dict[str, Any]]:
    taxonomy = dict(SKILL_TAXONOMY)
    taxonomy.update(_load_custom_taxonomy(skill_taxonomy_json))

    full_text = job_description or ""
    evidence_units = _split_evidence_units(full_text)
    extracted: List[Dict[str, Any]] = []
    skip_auto_alias = {"Go"}

    for skill_name, spec in taxonomy.items():
        aliases = list(spec.get("aliases", []))
        if skill_name not in skip_auto_alias:
            aliases.insert(0, skill_name)
        aliases = _merge_unique(str(alias) for alias in aliases)
        matched_aliases, evidence = _find_evidence(aliases, evidence_units, full_text)
        if not matched_aliases:
            continue

        level = _classify_requirement_level(evidence, matched_aliases)
        extracted.append({
            "name": skill_name,
            "category": spec.get("category", "unknown"),
            "requirement_level": level,
            "confidence": _confidence(level, evidence, len(matched_aliases)),
            "matched_aliases": matched_aliases,
            "evidence": evidence,
        })

    return sorted(extracted, key=lambda item: (-item["confidence"], item["name"]))


def _group_skills(skills: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    required = []
    preferred = []
    tool_skills = []
    soft_skills = []
    domain_knowledge = []

    tool_categories = {
        "ml_tool",
        "devops_tool",
        "dev_tool",
        "cloud_platform",
        "database",
        "frontend_framework",
        "backend_framework",
        "bi_tool",
        "operating_system",
    }

    for skill in skills:
        name = skill["name"]
        category = skill["category"]
        level = skill["requirement_level"]

        if level == "preferred":
            preferred.append(name)
        elif level == "required":
            required.append(name)

        if category in tool_categories:
            tool_skills.append(name)
        if category == "soft_skill":
            soft_skills.append(name)
        if category == "domain_knowledge":
            domain_knowledge.append(name)

    mentioned_not_classified = [
        skill["name"]
        for skill in skills
        if skill["requirement_level"] == "mentioned"
        and skill["category"] not in {"soft_skill", "domain_knowledge"}
    ]

    return {
        "required_skills": _merge_unique(required),
        "preferred_skills": _merge_unique(preferred),
        "mentioned_skills": _merge_unique(mentioned_not_classified),
        "tool_skills": _merge_unique(tool_skills),
        "soft_skills": _merge_unique(soft_skills),
        "domain_knowledge": _merge_unique(domain_knowledge),
    }


def _extract_single_job(
    job_title: str,
    job_description: str,
    company: str = "",
    industry: str = "",
    company_type: str = "",
    location: str = "",
    source_url: str = "",
    skill_taxonomy_json: str = "",
) -> Dict[str, Any]:
    notes = []
    if not job_title.strip():
        notes.append("job_title is empty; role category is inferred from JD only.")
    if not job_description.strip():
        notes.append("job_description is empty; extraction coverage is limited.")

    role = _detect_role_category(job_title, job_description)
    seniority = _detect_seniority(job_title, job_description)
    skills = _extract_skills(job_description, skill_taxonomy_json)
    grouped = _group_skills(skills)
    experience = _extract_experience(job_description)
    education = _extract_education(job_description)

    if not skills:
        notes.append("No known skill aliases were matched; consider passing skill_taxonomy_json for domain-specific terms.")
    if not experience:
        notes.append("No explicit experience requirement found.")
    if not education:
        notes.append("No explicit education requirement found.")

    return {
        "success": True,
        "metadata": {
            "job_title": job_title or "unknown",
            "company": company or "unknown",
            "industry": industry or "unknown",
            "company_type": company_type or "unknown",
            "location": location or "unknown",
            "source_url": source_url or "unknown",
        },
        "normalized_role_category": role["normalized_role_category"],
        "role_confidence": role["confidence"],
        "role_matched_aliases": role["matched_aliases"],
        "seniority": seniority["seniority"],
        "seniority_evidence": seniority["evidence"],
        "required_skills": grouped["required_skills"],
        "preferred_skills": grouped["preferred_skills"],
        "mentioned_skills": grouped["mentioned_skills"],
        "tool_skills": grouped["tool_skills"],
        "soft_skills": grouped["soft_skills"],
        "domain_knowledge": grouped["domain_knowledge"],
        "experience_requirements": experience,
        "education_requirements": education,
        "all_skills": skills,
        "extraction_notes": notes,
    }


@mcp.tool()
async def job_skill_extraction(
    job_title: str,
    job_description: str,
    company: str = "",
    industry: str = "",
    company_type: str = "",
    location: str = "",
    source_url: str = "",
    skill_taxonomy_json: str = "",
) -> str:
    """
    Extract and normalize skills and requirements from a single job description.

    Args:
        job_title: Original job title.
        job_description: Full job description or JD requirement text.
        company: Company name when available.
        industry: Company industry when available.
        company_type: Company type tag when available.
        location: Job location when available.
        source_url: Source URL when available.
        skill_taxonomy_json: Optional JSON skill taxonomy or alias dictionary.

    Returns:
        JSON string with normalized role category, required skills, preferred
        skills, tools, soft skills, domain knowledge, experience, education,
        confidence scores, and supporting evidence.
    """
    result = _extract_single_job(
        job_title=job_title,
        job_description=job_description,
        company=company,
        industry=industry,
        company_type=company_type,
        location=location,
        source_url=source_url,
        skill_taxonomy_json=skill_taxonomy_json,
    )
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
async def job_skill_extraction_from_text(raw_input: str, skill_taxonomy_json: str = "") -> str:
    """
    Normalize loose job text with an LLM, then extract job skills deterministically.

    Use this tool when the user input is not already split into job_title,
    job_description, company, location, and source_url fields.

    Args:
        raw_input: Loose natural-language job posting, pasted JD, or partially
            structured text.
        skill_taxonomy_json: Optional JSON skill taxonomy or alias dictionary.

    Returns:
        JSON string containing the LLM-normalized input, extraction result,
        and normalization notes.
    """
    if not raw_input.strip():
        result = _extract_single_job(
            job_title="",
            job_description="",
            skill_taxonomy_json=skill_taxonomy_json,
        )
        result["extraction_notes"].append("raw_input is empty; LLM normalization was skipped.")
        return json.dumps({
            "success": True,
            "normalization_method": "empty_input_fallback",
            "normalized_input": {
                "job_title": "unknown",
                "job_description": "",
                "company": "unknown",
                "industry": "unknown",
                "company_type": "unknown",
                "location": "unknown",
                "source_url": "unknown",
                "normalization_notes": ["raw_input was empty."],
            },
            "extraction_result": result,
        }, ensure_ascii=False, indent=2)

    try:
        normalized = await _structure_job_input_with_llm(raw_input)
        normalization_method = "llm"
    except Exception as exc:
        normalized = {
            "job_title": "unknown",
            "job_description": raw_input,
            "company": "unknown",
            "industry": "unknown",
            "company_type": "unknown",
            "location": "unknown",
            "source_url": "unknown",
            "normalization_notes": [
                f"LLM normalization failed; used raw_input as job_description. Error: {exc}"
            ],
        }
        normalization_method = "raw_text_fallback"

    result = _extract_single_job(
        job_title=normalized["job_title"],
        job_description=normalized["job_description"],
        company=normalized["company"],
        industry=normalized["industry"],
        company_type=normalized["company_type"],
        location=normalized["location"],
        source_url=normalized["source_url"],
        skill_taxonomy_json=skill_taxonomy_json,
    )
    result["extraction_notes"].extend(normalized.get("normalization_notes", []))

    return json.dumps({
        "success": result["success"],
        "normalization_method": normalization_method,
        "normalized_input": normalized,
        "extraction_result": result,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
async def role_skill_profile(role_query: str) -> str:
    """
    Return a deterministic skill profile for a target role name.

    Use this when the user asks what skills a role requires but does not provide
    a full job description. This avoids depending on live web search for common
    role-level skill analysis.

    Args:
        role_query: Target role name or natural-language role skill query.

    Returns:
        JSON string with required, preferred, tools, experience, education, and notes.
    """
    role_name, profile, matched_aliases = _find_role_profile(role_query)

    if not profile:
        return json.dumps({
            "success": False,
            "query": role_query,
            "matched_role": "unknown",
            "required": [],
            "preferred": [],
            "tools": [],
            "experience": [],
            "education": [],
            "notes": [
                "No built-in role profile matched the query. Use job_skill_extraction_from_text for a pasted JD or job_market_search for market JD samples."
            ],
        }, ensure_ascii=False, indent=2)

    return json.dumps({
        "success": True,
        "query": role_query,
        "matched_role": role_name,
        "normalized_role_category": profile["normalized_role_category"],
        "matched_aliases": matched_aliases,
        "required": profile["required"],
        "preferred": profile["preferred"],
        "tools": profile["tools"],
        "experience": profile["experience"],
        "education": profile["education"],
        "notes": [
            "Built-in role profile used for fast target-role skill analysis.",
            "For current market demand or company-specific JD evidence, run job_market_search and job_skill_extraction_from_search_results."
        ],
    }, ensure_ascii=False, indent=2)


def _get_job_value(job: Dict[str, Any], keys: List[str]) -> str:
    for key in keys:
        value = job.get(key)
        if value is not None:
            return str(value)
    return ""


def _extract_jobs_from_search_text(search_results: str) -> Tuple[List[Dict[str, str]], List[str]]:
    """Parse the structured text format produced by Job Market Search Skill."""
    notes = []
    text = search_results or ""

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict) and isinstance(parsed.get("jobs"), dict):
            return [parsed["jobs"]], ["Parsed search results as JSON object with one jobs object."]
        if isinstance(parsed, dict) and isinstance(parsed.get("jobs"), list):
            jobs = [job for job in parsed["jobs"] if isinstance(job, dict)]
            skipped = len(parsed["jobs"]) - len(jobs)
            parse_notes = ["Parsed search results as JSON object with jobs."]
            if skipped:
                parse_notes.append(f"Skipped {skipped} non-object item(s) in jobs.")
            return jobs, parse_notes
        if isinstance(parsed, list):
            jobs = [job for job in parsed if isinstance(job, dict)]
            skipped = len(parsed) - len(jobs)
            parse_notes = ["Parsed search results as JSON array."]
            if skipped:
                parse_notes.append(f"Skipped {skipped} non-object item(s) in array.")
            return jobs, parse_notes
    except json.JSONDecodeError:
        pass

    jobs: List[Dict[str, str]] = []
    current: Dict[str, str] = {}
    current_key = ""
    in_jobs_section = False

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            continue

        lower = stripped.lower()
        if lower == "jobs:":
            in_jobs_section = True
            continue
        if in_jobs_section and lower.endswith(":") and not stripped.startswith("- "):
            if lower not in {
                "title:",
                "normalized_role:",
                "company:",
                "company_type:",
                "location:",
                "seniority:",
                "posting_date:",
                "source:",
                "url:",
                "description_excerpt:",
                "job_description:",
            }:
                break

        if not in_jobs_section:
            continue

        if stripped.startswith("- "):
            if current:
                jobs.append(current)
            current = {}
            current_key = ""
            stripped = stripped[2:].strip()
            if not stripped:
                continue

        if ":" in stripped:
            key, value = stripped.split(":", 1)
            current_key = key.strip()
            current[current_key] = value.strip()
        elif current_key and current:
            current[current_key] = _normalize_whitespace(f"{current[current_key]} {stripped}")

    if current:
        jobs.append(current)

    if not jobs:
        notes.append("No jobs parsed from search result text. Expected a jobs: section or JSON list.")
    else:
        notes.append("Parsed search results from structured text jobs: section.")

    return jobs, notes


@mcp.tool()
async def batch_job_skill_extraction(jobs_json: str, skill_taxonomy_json: str = "") -> str:
    """
    Extract and normalize skills and requirements from multiple job postings.

    Args:
        jobs_json: JSON array of job objects. Supported keys include title,
            job_title, description, job_description, company, industry,
            company_type, location, url, and source_url.
        skill_taxonomy_json: Optional JSON skill taxonomy or alias dictionary.

    Returns:
        JSON string with per-job extraction results and batch notes.
    """
    notes = []
    try:
        jobs = json.loads(jobs_json)
    except json.JSONDecodeError as exc:
        return json.dumps({
            "success": False,
            "error": f"Invalid jobs_json: {exc}",
            "results": [],
        }, ensure_ascii=False, indent=2)

    if not isinstance(jobs, list):
        return json.dumps({
            "success": False,
            "error": "jobs_json must be a JSON array.",
            "results": [],
        }, ensure_ascii=False, indent=2)

    results = []
    for index, job in enumerate(jobs):
        if not isinstance(job, dict):
            notes.append(f"Item {index} skipped because it is not an object.")
            continue
        results.append(_extract_single_job(
            job_title=_get_job_value(job, ["job_title", "title"]),
            job_description=_get_job_value(job, ["job_description", "description", "jd"]),
            company=_get_job_value(job, ["company", "company_name"]),
            industry=_get_job_value(job, ["industry"]),
            company_type=_get_job_value(job, ["company_type"]),
            location=_get_job_value(job, ["location"]),
            source_url=_get_job_value(job, ["source_url", "url", "link"]),
            skill_taxonomy_json=skill_taxonomy_json,
        ))

    return json.dumps({
        "success": True,
        "job_count": len(results),
        "results": results,
        "batch_notes": notes,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
async def job_skill_extraction_from_search_results(search_results: Any, skill_taxonomy_json: str = "") -> str:
    """
    Extract skills from Job Market Search Skill output.

    Args:
        search_results: Structured text or JSON returned by job_market_search.
            The parser supports the prompt-defined jobs: section with fields
            such as title, company, location, url, description_excerpt, and
            job_description.
        skill_taxonomy_json: Optional JSON skill taxonomy or alias dictionary.

    Returns:
        JSON string with parsed job count, per-job skill extraction results,
        and integration notes.
    """
    if not isinstance(search_results, str):
        search_results = json.dumps(search_results, ensure_ascii=False)

    jobs, notes = _extract_jobs_from_search_text(search_results)
    results = []

    for job in jobs:
        job_description = _get_job_value(job, ["job_description", "description", "description_excerpt", "jd"])
        result = _extract_single_job(
            job_title=_get_job_value(job, ["job_title", "title"]),
            job_description=job_description,
            company=_get_job_value(job, ["company", "company_name"]),
            industry=_get_job_value(job, ["industry"]),
            company_type=_get_job_value(job, ["company_type"]),
            location=_get_job_value(job, ["location"]),
            source_url=_get_job_value(job, ["source_url", "url", "link"]),
            skill_taxonomy_json=skill_taxonomy_json,
        )
        if "description_excerpt" in job and "job_description" not in job:
            result["extraction_notes"].append(
                "Only description_excerpt was available from search results; full JD extraction may be incomplete."
            )
        results.append(result)

    return json.dumps({
        "success": bool(jobs),
        "parsed_job_count": len(jobs),
        "results": results,
        "integration_notes": notes,
    }, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
