"""协作编程示例

演示如何使用AgentForge的辩论模式进行协作编程。
多个Agent提出不同的实现方案，通过辩论选择最优方案。
"""

import asyncio
import logging

from agentforge.agents.coder import CoderAgent
from agentforge.agents.reviewer import ReviewerAgent
from agentforge.agents.planner_agent import PlannerAgent
from agentforge.orchestrator.debate import DebateOrchestrator
from agentforge.orchestrator.sequential import SequentialOrchestrator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


async def main():
    """协作编程流程：规划 -> 辩论方案 -> 实现 -> 审查"""
    print("=" * 60)
    print("AgentForge 协作编程示例")
    print("=" * 60)

    # 创建Agent
    planner = PlannerAgent(name="planner", verbose=True)
    coder1 = CoderAgent(name="coder_approach_a", verbose=True)
    coder2 = CoderAgent(name="coder_approach_b", verbose=True)
    reviewer = ReviewerAgent(name="code_reviewer", verbose=True)

    task = "设计并实现一个LRU缓存，要求支持O(1)的get和put操作"

    # 阶段1：规划
    print(f"\n任务: {task}")
    print("-" * 60)

    print("\n[阶段1] 任务规划...")
    plan_result = await planner.run(task)
    print(f"规划结果: {plan_result[:300]}")

    # 阶段2：辩论不同实现方案
    print("\n[阶段2] 方案辩论...")
    debate_orch = DebateOrchestrator(
        name="implementation_debate",
        max_rounds=2,
    )
    debate_orch.add_agent(coder1)
    debate_orch.add_agent(coder2)

    debate_task = f"请提出LRU缓存的实现方案。任务详情: {task}"
    debate_result = await debate_orch.orchestrate(debate_task)

    print(f"辩论结果: 成功={debate_result.success}")
    print(f"辩论轮次: {debate_result.results.get('rounds', 0)}")
    print(f"方案输出:\n{debate_result.final_output[:500]}")

    # 阶段3：选择最优方案并审查
    print("\n[阶段3] 代码审查...")
    review_task = f"请审查以下LRU缓存实现方案:\n{debate_result.final_output[:1000]}"
    review_result = await reviewer.run(review_task)

    print("\n" + "=" * 60)
    print("协作编程完成!")
    print(f"审查结果:\n{review_result[:500]}")


if __name__ == "__main__":
    asyncio.run(main())
