"""串行编排器

按顺序执行多个Agent，前一个Agent的输出作为后一个的输入。
适用于有明确先后依赖关系的任务流。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.core.agent import Agent
from agentforge.orchestrator.base import OrchestrationResult, Orchestrator

logger = logging.getLogger(__name__)


class SequentialOrchestrator(Orchestrator):
    """
    串行编排器。

    按照Agent的添加顺序依次执行，前一个Agent的输出
    自动成为下一个Agent的输入上下文。

    适用场景：
    - 流水线式的处理流程（如：研究 -> 规划 -> 编码 -> 审查）
    - 有明确阶段划分的任务
    - 需要逐步细化的任务

    执行流程：
    ```
    Task -> Agent1 -> Output1 -> Agent2 -> Output2 -> ... -> FinalOutput
    ```

    Attributes:
        pass_intermediate: 是否传递中间结果
    """

    def __init__(self, name: str = "sequential", pass_intermediate: bool = True) -> None:
        super().__init__(name=name)
        self.pass_intermediate = pass_intermediate

    async def orchestrate(self, task: str, context: dict[str, Any] | None = None) -> OrchestrationResult:
        """
        串行执行所有Agent。

        Args:
            task: 任务描述
            context: 额外上下文

        Returns:
            编排结果，包含每个Agent的输出和最终输出
        """
        if not self._agents:
            return OrchestrationResult(
                success=False,
                final_output="没有注册任何Agent",
            )

        shared_context = self._prepare_context(task, context)
        current_input = task
        agent_outputs: dict[str, str] = {}
        last_output = ""

        logger.info(f"串行编排开始: {len(self._agents)} 个Agent")

        for i, agent in enumerate(self._agents):
            logger.info(f"执行Agent [{i+1}/{len(self._agents)}]: {agent.name}")

            try:
                # 构建输入
                if i > 0 and self.pass_intermediate:
                    # 将前一个Agent的输出加入上下文
                    agent_context = {
                        **shared_context,
                        "previous_output": current_input,
                        "step": i + 1,
                        "total_steps": len(self._agents),
                    }
                else:
                    agent_context = shared_context

                # 执行Agent
                output = await agent.run(current_input, agent_context)
                agent_outputs[agent.name] = output
                last_output = output

                # 更新下一个Agent的输入
                current_input = output

                logger.info(f"Agent '{agent.name}' 完成: {str(output)[:100]}...")

            except Exception as e:
                logger.error(f"Agent '{agent.name}' 执行失败: {e}")
                agent_outputs[agent.name] = f"执行失败: {e}"
                # 串行执行中某个Agent失败，可以选择终止或继续
                return OrchestrationResult(
                    success=False,
                    results={"failed_agent": agent.name, "error": str(e)},
                    final_output=f"在Agent '{agent.name}' 处失败: {e}",
                    agent_outputs=agent_outputs,
                )

        logger.info("串行编排完成")

        return OrchestrationResult(
            success=True,
            results={"agents_executed": len(self._agents)},
            final_output=last_output,
            agent_outputs=agent_outputs,
        )
