"""并行编排器

并行执行多个Agent，汇总结果。
适用于可以独立处理的任务。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from agentforge.core.agent import Agent
from agentforge.orchestrator.base import OrchestrationResult, Orchestrator

logger = logging.getLogger(__name__)


class ParallelOrchestrator(Orchestrator):
    """
    并行编排器。

    同时执行所有Agent，收集各自的结果后进行汇总。

    适用场景：
    - 多角度分析同一问题
    - 并行处理独立的子任务
    - 需要快速得到多方面结果

    执行流程：
    ```
              ┌─> Agent1 ─> Output1 ─┐
    Task ─────┼─> Agent2 ─> Output2 ─┼─> Aggregate ─> FinalOutput
              └─> Agent3 ─> Output3 ─┘
    ```

    Attributes:
        aggregation_strategy: 结果聚合策略 ("concat", "best", "custom")
    """

    def __init__(
        self,
        name: str = "parallel",
        aggregation_strategy: str = "concat",
    ) -> None:
        super().__init__(name=name)
        self.aggregation_strategy = aggregation_strategy

    async def orchestrate(self, task: str, context: dict[str, Any] | None = None) -> OrchestrationResult:
        """
        并行执行所有Agent。

        Args:
            task: 任务描述
            context: 额外上下文

        Returns:
            编排结果
        """
        if not self._agents:
            return OrchestrationResult(
                success=False,
                final_output="没有注册任何Agent",
            )

        shared_context = self._prepare_context(task, context)
        logger.info(f"并行编排开始: {len(self._agents)} 个Agent")

        # 创建所有Agent的执行任务
        tasks = []
        for agent in self._agents:
            tasks.append(self._execute_agent(agent, task, shared_context))

        # 并行执行
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 收集结果
        agent_outputs: dict[str, str] = {}
        successful_results = []

        for agent, result in zip(self._agents, results):
            if isinstance(result, Exception):
                logger.error(f"Agent '{agent.name}' 执行失败: {result}")
                agent_outputs[agent.name] = f"执行失败: {result}"
            else:
                agent_outputs[agent.name] = str(result)
                successful_results.append(str(result))
                logger.info(f"Agent '{agent.name}' 完成")

        # 聚合结果
        final_output = self._aggregate_results(agent_outputs, successful_results)

        logger.info("并行编排完成")

        return OrchestrationResult(
            success=len(successful_results) > 0,
            results={
                "agents_executed": len(self._agents),
                "agents_succeeded": len(successful_results),
            },
            final_output=final_output,
            agent_outputs=agent_outputs,
        )

    async def _execute_agent(self, agent: Agent, task: str, context: dict[str, Any]) -> str:
        """执行单个Agent"""
        return await agent.run(task, context)

    def _aggregate_results(
        self,
        agent_outputs: dict[str, str],
        successful_results: list[str],
    ) -> str:
        """
        聚合多个Agent的结果。

        Args:
            agent_outputs: 所有Agent的输出
            successful_results: 成功的结果列表

        Returns:
            聚合后的最终输出
        """
        if not successful_results:
            return "所有Agent执行失败"

        if self.aggregation_strategy == "concat":
            # 简单拼接
            parts = []
            for agent_name, output in agent_outputs.items():
                parts.append(f"=== {agent_name} 的输出 ===\n{output}")
            return "\n\n".join(parts)

        elif self.aggregation_strategy == "best":
            # 选择最长的结果（启发式：最详细的通常是质量最高的）
            best_output = max(successful_results, key=len)
            return best_output

        else:
            # 默认拼接
            return "\n\n".join(successful_results)
