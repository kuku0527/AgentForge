"""研究报告示例

演示如何使用AgentForge进行协作式研究报告生成。
多个Agent从不同角度分析同一主题，最终汇总成报告。
"""

import asyncio
import logging

from agentforge.agents.researcher import ResearcherAgent
from agentforge.agents.reviewer import ReviewerAgent
from agentforge.orchestrator.parallel import ParallelOrchestrator
from agentforge.orchestrator.sequential import SequentialOrchestrator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


async def main():
    """研究报告流程：多角度研究 -> 汇总 -> 审查"""
    print("=" * 60)
    print("AgentForge 研究报告示例")
    print("=" * 60)

    # 创建研究员Agent（多个，从不同角度研究）
    researcher_tech = ResearcherAgent(name="researcher_tech", verbose=True)
    researcher_market = ResearcherAgent(name="researcher_market", verbose=True)
    reviewer = ReviewerAgent(name="report_reviewer", verbose=True)

    # 阶段1：并行研究
    parallel_orch = ParallelOrchestrator(
        name="research_phase",
        aggregation_strategy="concat",
    )
    parallel_orch.add_agent(researcher_tech)
    parallel_orch.add_agent(researcher_market)

    # 阶段2：审查汇总
    review_orch = SequentialOrchestrator(name="review_phase")
    review_orch.add_agent(reviewer)

    # 执行并行研究
    topic = "AI Agent技术的发展趋势和应用前景"
    print(f"\n研究主题: {topic}")
    print("-" * 60)

    print("\n[阶段1] 多角度并行研究...")
    research_result = await parallel_orch.orchestrate(topic)

    print(f"\n研究完成: 成功={research_result.success}")
    print(f"汇总结果:\n{research_result.final_output[:500]}")

    # 将研究结果作为审查输入
    print("\n[阶段2] 报告审查...")
    review_task = f"请审查以下研究报告的质量:\n{research_result.final_output[:1000]}"
    review_result = await review_orch.orchestrate(review_task)

    print("\n" + "=" * 60)
    print("最终报告:")
    print(review_result.final_output[:500])


if __name__ == "__main__":
    asyncio.run(main())
