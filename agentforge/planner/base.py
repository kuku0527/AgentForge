"""规划器接口

定义规划器的抽象基类，所有规划策略都需要实现此接口。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel


class PlanStep(BaseModel):
    """计划步骤"""
    id: int
    description: str
    dependencies: list[int] = []
    status: str = "pending"  # pending, in_progress, completed, failed
    result: Any = None

    class Config:
        arbitrary_types_allowed = True


class Plan(BaseModel):
    """执行计划"""
    goal: str
    steps: list[PlanStep]
    current_step: int = 0
    is_complete: bool = False

    def get_next_step(self) -> PlanStep | None:
        """获取下一个待执行的步骤"""
        for step in self.steps:
            if step.status == "pending":
                # 检查依赖是否都已完成
                deps_met = all(
                    self.steps[dep_id].status == "completed"
                    for dep_id in step.dependencies
                    if dep_id < len(self.steps)
                )
                if deps_met:
                    return step
        return None

    def mark_step(self, step_id: int, status: str, result: Any = None) -> None:
        """标记步骤状态"""
        if 0 <= step_id < len(self.steps):
            self.steps[step_id].status = status
            self.steps[step_id].result = result
            if all(s.status in ("completed", "failed") for s in self.steps):
                self.is_complete = True


class Planner(ABC):
    """
    规划器抽象基类。

    规划器负责将复杂任务分解为可执行的步骤序列。
    不同的规划策略适用于不同的场景：
    - RePlanner: 根据执行反馈动态调整计划
    - TreeOfThought: 多路径搜索，评估和回溯
    """

    @abstractmethod
    async def create_plan(self, goal: str, context: dict[str, Any] | None = None) -> Plan:
        """
        创建执行计划。

        Args:
            goal: 任务目标
            context: 额外上下文信息

        Returns:
            执行计划
        """
        ...

    @abstractmethod
    async def replan(self, plan: Plan, feedback: str, context: dict[str, Any] | None = None) -> Plan:
        """
        根据反馈重新规划。

        Args:
            plan: 当前计划
            feedback: 执行反馈
            context: 额外上下文

        Returns:
            更新后的计划
        """
        ...

    def format_plan(self, plan: Plan) -> str:
        """将计划格式化为可读字符串"""
        lines = [f"目标: {plan.goal}", "计划步骤:"]
        for step in plan.steps:
            status_icon = {
                "pending": "[ ]",
                "in_progress": "[>]",
                "completed": "[v]",
                "failed": "[x]",
            }.get(step.status, "[?]")
            lines.append(f"  {step.id}. {status_icon} {step.description}")
        return "\n".join(lines)
