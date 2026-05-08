"""规划Agent

擅长任务分解和规划的Agent实现。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.planner.base import Plan, Planner
from agentforge.planner.replan import RePlanner

logger = logging.getLogger(__name__)


class PlannerAgent(Agent):
    """
    规划Agent。

    专注于任务分解和规划：
    - 任务分析：理解复杂任务的需求
    - 任务分解：将大任务拆分为可执行的小步骤
    - 依赖分析：识别步骤间的依赖关系
    - 动态调整：根据执行反馈调整计划

    工作流程：
    1. Think: 分析任务复杂度，选择规划策略
    2. Act: 创建详细的执行计划
    3. Observe: 评估计划质量，决定是否需要调整
    """

    PLANNER_SYSTEM_PROMPT = """你是一个专业的规划Agent，擅长任务分解和计划制定。

你的规划方法：
1. 理解任务的最终目标和约束条件
2. 将复杂任务分解为可管理的子任务
3. 识别子任务之间的依赖关系
4. 为每个子任务分配适当的资源
5. 制定风险应对方案

你擅长：
- 复杂任务分解
- 依赖关系分析
- 资源分配优化
- 风险评估
- 动态计划调整

当你认为规划任务完成时，请在计划说明中包含"任务完成"。"""

    def __init__(
        self,
        name: str = "planner",
        bus: Any = None,
        planner: Planner | None = None,
        verbose: bool = False,
    ) -> None:
        super().__init__(
            name=name,
            description="规划Agent，擅长任务分解和计划制定",
            system_prompt=self.PLANNER_SYSTEM_PROMPT,
            bus=bus,
            verbose=verbose,
        )

        # 使用指定的规划器或默认的重规划器
        self._planner = planner or RePlanner()
        self._current_plan: Plan | None = None
        self._planning_iterations = 0

    async def think(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        分析任务，选择规划策略。

        Args:
            task: 任务描述
            context: 额外上下文

        Returns:
            规划策略
        """
        self._planning_iterations += 1

        if self._planning_iterations == 1:
            thought = f"分析任务: {task}\n"
            thought += "判断任务类型和复杂度\n"
            thought += "选择规划策略: "

            # 根据任务特征选择策略
            if any(kw in task.lower() for kw in ["复杂", "多步", "系统", "完整"]):
                thought += "使用深度分解策略"
            else:
                thought += "使用标准分解策略"
        else:
            thought = f"第{self._planning_iterations}次规划迭代。"
            if self._current_plan:
                thought += f"当前计划有{len(self._current_plan.steps)}个步骤。"
                thought += "根据反馈调整计划。"

        return thought

    async def act(self, thought: str, task: str, context: dict[str, Any] | None = None) -> Any:
        """
        创建执行计划。

        Args:
            thought: 规划策略
            task: 原始任务
            context: 额外上下文

        Returns:
            执行计划
        """
        if self._current_plan and self._planning_iterations > 1:
            # 重规划
            feedback = context.get("feedback", "") if context else ""
            self._current_plan = await self._planner.replan(
                self._current_plan, feedback, context
            )
        else:
            # 初始规划
            self._current_plan = await self._planner.create_plan(task, context)

        # 格式化计划
        plan_text = self._planner.format_plan(self._current_plan)

        return {
            "plan": self._current_plan,
            "plan_text": plan_text,
            "steps_count": len(self._current_plan.steps),
        }

    async def observe(self, thought: str, action_result: Any, task: str) -> str:
        """
        评估计划质量。

        Args:
            thought: 规划策略
            action_result: 计划结果
            task: 原始任务

        Returns:
            评估结果
        """
        if isinstance(action_result, dict):
            plan = action_result.get("plan")
            steps_count = action_result.get("steps_count", 0)
            plan_text = action_result.get("plan_text", "")

            # 评估计划
            evaluation = f"已生成计划，包含{steps_count}个步骤。\n"
            evaluation += f"计划详情:\n{plan_text}\n"

            # 检查计划质量
            if steps_count < 2:
                evaluation += "警告: 计划过于简单，可能需要更详细的分解。"
            elif steps_count > 10:
                evaluation += "警告: 计划步骤过多，可能需要合并一些步骤。"
            else:
                evaluation += "计划结构合理。"

            evaluation += "\n任务完成"
            return evaluation

        return f"规划操作完成: {str(action_result)[:200]}"

    def get_current_plan(self) -> Plan | None:
        """获取当前计划"""
        return self._current_plan

    def get_next_step(self) -> str | None:
        """获取下一个待执行步骤"""
        if self._current_plan:
            step = self._current_plan.get_next_step()
            if step:
                return step.description
        return None

    def mark_step_complete(self, step_id: int, result: Any = None) -> None:
        """标记步骤完成"""
        if self._current_plan:
            self._current_plan.mark_step(step_id, "completed", result)

    def mark_step_failed(self, step_id: int, result: Any = None) -> None:
        """标记步骤失败"""
        if self._current_plan:
            self._current_plan.mark_step(step_id, "failed", result)
