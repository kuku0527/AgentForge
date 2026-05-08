"""代码审查示例

演示如何使用AgentForge进行自动化代码审查。
ReviewerAgent会对CoderAgent生成的代码进行质量评估。
"""

import asyncio
import logging

from agentforge.agents.coder import CoderAgent
from agentforge.agents.reviewer import ReviewerAgent
from agentforge.orchestrator.sequential import SequentialOrchestrator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


async def main():
    """代码审查流程：生成代码 -> 审查代码"""
    print("=" * 60)
    print("AgentForge 代码审查示例")
    print("=" * 60)

    # 创建Agent
    coder = CoderAgent(name="coder", verbose=True)
    reviewer = ReviewerAgent(name="reviewer", verbose=True)

    # 创建串行编排器：先编码，后审查
    orchestrator = SequentialOrchestrator(name="code_review_pipeline")
    orchestrator.add_agent(coder)
    orchestrator.add_agent(reviewer)

    # 执行任务
    task = "编写一个快速排序算法，要求支持自定义比较函数"

    print(f"\n任务: {task}")
    print("-" * 60)

    result = await orchestrator.orchestrate(task)

    print("\n" + "=" * 60)
    print("执行结果:")
    print(f"  成功: {result.success}")
    print(f"  最终输出:\n{result.final_output[:500]}")

    print("\n各Agent输出:")
    for agent_name, output in result.agent_outputs.items():
        print(f"\n--- {agent_name} ---")
        print(output[:300])


if __name__ == "__main__":
    asyncio.run(main())
