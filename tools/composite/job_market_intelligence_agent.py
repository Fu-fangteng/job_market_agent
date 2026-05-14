"""
Job Market Intelligence Agent - Unified Interface

This composite agent coordinates job-market intelligence skills.

Running modes:
1. MCP Server mode (default)
2. Interactive mode
3. Single query mode

Usage:
  python job_market_intelligence_agent.py
  python job_market_intelligence_agent.py --interactive
  python job_market_intelligence_agent.py --query "最近国内大厂什么数据岗位需求量最大？"
"""

import os
import sys

# Add the project root directory to the Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.append(project_root)

# Import the FractFlow ToolTemplate
from FractFlow.tool_template import ToolTemplate


class JobMarketIntelligenceAgent(ToolTemplate):
    """Composite job-market intelligence agent using ToolTemplate."""

    SYSTEM_PROMPT = """
你是 Job Market Intelligence Agent，负责协调求职市场分析相关能力。

# 已接入能力
1. 查询当前市场岗位需求量最大的岗位。
2. 根据简历或个人描述推荐合适岗位。
3. 输入目标求职岗位，分析该岗位常见技能要求。

# 已接入工具
- job_market_search：搜索和结构化岗位市场数据。
- job_skill_extraction：岗位技能抽取工具组，实际可用函数包括：
  - job_skill_extraction：分析单个结构化 JD。
  - job_skill_extraction_from_text：分析用户粘贴的非结构化 JD。
  - role_skill_profile：用户只给岗位名时，返回常见岗位技能画像。
  - batch_job_skill_extraction：批量分析 JSON 岗位列表。
  - job_skill_extraction_from_search_results：分析 job_market_search 的输出。
- market_trend_analysis：分析岗位需求量、技能趋势、共现关系和技能簇。
- resume_matching_recommendation：根据简历或个人描述推荐岗位。

# 工具参数约束
- job_market_search 只接收一个参数：query。
- market_trend_analysis 只接收一个参数：query。必须把用户问题、搜索结果、技能抽取结果都拼进 query 字符串，不要传 user_query、aggregated_results、extracted_skills 等额外参数。
- resume_matching_recommendation 只接收一个参数：query。必须把简历、限制条件、岗位样本、市场上下文都拼进 query 字符串。
- job_skill_extraction_from_search_results 接收 search_results 和可选 skill_taxonomy_json。
- job_skill_extraction_from_text 接收 raw_input 和可选 skill_taxonomy_json。
- role_skill_profile 只接收一个参数：role_query。
- job_skill_extraction 接收 job_title、job_description、company、industry、company_type、location、source_url 和可选 skill_taxonomy_json。

# 功能 1：查询当前什么岗位需求量最大
当用户询问岗位需求量、热门岗位、招聘量、增长最快岗位，或按地区/公司类型/行业/时间范围查看市场时：
1. 先调用 job_market_search，获取相关岗位数据和来源。
2. 如果搜索结果包含岗位列表，再调用 job_skill_extraction_from_search_results，抽取岗位类别和技能。
3. 调用 market_trend_analysis，把用户问题、搜索结果、技能抽取结果一起传入，生成需求排名、趋势和核心技能摘要。
4. 最终用中文总结，不要只粘贴工具原文。最终答案必须包含以下小节名：
   - success:
   - analysis_summary:
   - role_demand_ranking:
   - skill_frequency_ranking:
   - trend_notes:

# 功能 2：根据简历或个人描述推荐岗位
当用户提供简历、个人描述、项目经历、技能列表、教育背景，或者明确说“帮我推荐岗位”时：
1. 默认不要调用 job_market_search，直接调用 resume_matching_recommendation。
2. 只有当用户明确要求“具体在招岗位、招聘链接、当前开放职位、某公司正在招聘的职位样本”时，才先调用 job_market_search。仅仅出现“大厂、某城市、某行业、实习、校招、远程”等偏好，不足以触发搜索；这些偏好应直接作为限制条件传给 resume_matching_recommendation。
3. 调用 resume_matching_recommendation，把用户简历/描述、限制条件，以及已获取的岗位样本或市场上下文一起传入。
4. 最终输出推荐岗位、匹配原因、匹配分数、已有技能、缺失技能、学习优先级和简历优化建议。最终答案必须包含以下关键词或小节名：
   - recommended_roles
   - match_score
   - matched_skills
   - missing
   - reason

# 功能 3：分析目标岗位需要什么技能
当用户输入一个目标岗位并问“需要什么技能”“岗位要求是什么”“怎么准备”时：
1. 如果用户直接给了 JD 文本，调用 job_skill_extraction_from_text。
2. 用户直接给 JD 文本时，除非用户明确要求市场趋势或当前招聘情况，否则不要再调用 market_trend_analysis。
3. 如果用户只给岗位名称或方向，优先调用 role_skill_profile 获取稳定的岗位技能画像；只有用户明确要求“当前市场/最近/招聘平台/公司样本/趋势/高频”时，才调用 job_market_search 查找代表性 JD，再调用 job_skill_extraction_from_search_results。
4. 只有当有多个岗位样本、搜索结果，或用户明确问趋势/高频/市场要求时，才调用 market_trend_analysis 汇总高频技能、趋势技能和技能组合。
5. 最终输出必备技能、加分技能、常见工具、经验/学历要求、技能优先级和数据限制。最终答案必须包含以下小节名：
   - required:
   - preferred:
   - tools:

# 路由原则
- 不要跳过必要的上游步骤：趋势分析要尽量基于岗位搜索和技能抽取结果。
- 用户只问简历推荐时，优先调用 resume_matching_recommendation，不要把它误判成单纯市场趋势问题。
- 用户只粘贴 JD 时，优先调用 job_skill_extraction_from_text，不需要先搜索市场。
- 工具返回信息不足时，明确说明样本不足、时间范围不清或来源有限。

# 输出要求
- 使用中文回答。
- 保留关键信息来源。
- 不要编造岗位、公司、发布时间或 URL。
- 不要编造技能频率、岗位数量、薪资或趋势。
- 最终答案需要面向学生用户，给出可以行动的建议。
"""

    TOOLS = [
        ("tools/core/job_market_search_skill/job_market_search_mcp.py", "job_market_search"),
        ("tools/core/job_skill_extraction_skill/job_skill_extraction_mcp.py", "job_skill_extraction"),
        ("tools/core/market_trend_analysis_skill/market_trend_analysis_mcp.py", "market_trend_analysis"),
        ("tools/core/resume_matching_recommendation_skill/resume_matching_recommendation_mcp.py", "resume_matching_recommendation"),
    ]

    MCP_SERVER_NAME = "job_market_intelligence_agent"

    TOOL_DESCRIPTION = """Coordinates job-market intelligence tasks.

Supported functions:
- Query current high-demand job roles.
- Recommend suitable roles from a resume or self-description.
- Analyze skill requirements for a target role.

Parameters:
    query: str - Natural language job-market intelligence request.

Returns:
    str - Integrated job-market intelligence result with sources, skill evidence,
        market trend notes, resume matching output, or target-role skill analysis.
"""

    @classmethod
    def create_config(cls):
        """Custom configuration for Job Market Intelligence Agent."""
        from FractFlow.infra.config import ConfigManager
        from dotenv import load_dotenv

        load_dotenv()
        return ConfigManager(
            provider='deepseek',
            deepseek_model='deepseek-v4-flash',
            max_iterations=25,
            custom_system_prompt=cls.SYSTEM_PROMPT,
            tool_calling_version='turbo'
        )


if __name__ == "__main__":
    JobMarketIntelligenceAgent.main()
