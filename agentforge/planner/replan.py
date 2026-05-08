"""RePlan策略

动态重规划策略，根据执行反馈实时调整计划。
当某个步骤失败或发现新的信息时，自动重新规划后续步骤。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.planner.base import Plan, PlanStep, Planner

logger = logging.getLogger(__name__)


class RePlanner(Planner):
    """
    动态重规划器（RePlan策略）。

    核心思想：计划不是一成不变的，应该根据执行过程中的反馈动态调整。

    工作流程：
    1. 根据目标创建初始计划
    2. 执行每个步骤，收集反馈
    3. 如果某个步骤失败或发现新信息，重新规划后续步骤
    4. 保留已完成的步骤，只调整未完成的部分

    适用场景：
    - 不确定性较高的任务
    - 需要根据中间结果调整方向的任务
    - 长期规划任务
    """

    def __init__(self, max_replans: int = 3, preserve_completed: bool = True) -> None:
        """
        初始化重规划器。

        Args:
            max_replans: 最大重规划次数
            preserve_completed: 重规划时是否保留已完成的步骤
        """
        self.max_replans = max_replans
        self.preserve_completed = preserve_completed
        self._replan_count = 0
        self._plan_history: list[Plan] = []

    async def create_plan(self, goal: str, context: dict[str, Any] | None = None) -> Plan:
        """
        创建初始执行计划。

        基于任务目标和上下文，将任务分解为有序的步骤。

        Args:
            goal: 任务目标描述
            context: 上下文信息，可能包含约束条件等

        Returns:
            初始执行计划
        """
        self._replan_count = 0
        self._plan_history.clear()

        # 分析目标，生成步骤
        steps = self._decompose_goal(goal, context or {})
        plan = Plan(goal=goal, steps=steps)
        self._plan_history.append(plan)

        logger.info(f"创建初始计划: {len(steps)} 个步骤")
        return plan

    async def replan(self, plan: Plan, feedback: str, context: dict[str, Any] | None = None) -> Plan:
        """
        根据反馈重新规划。

        分析反馈，判断哪些步骤需要调整，然后重新生成后续计划。

        Args:
            plan: 当前计划
            feedback: 执行反馈（可能是错误信息或新发现的信息）
            context: 额外上下文

        Returns:
            更新后的计划
        """
        if self._replan_count >= self.max_replans:
            logger.warning(f"已达最大重规划次数 {self.max_replans}，返回当前计划")
            return plan

        self._replan_count += 1
        logger.info(f"第 {self._replan_count} 次重规划")

        # 分析反馈
        analysis = self._analyze_feedback(feedback, plan)

        if self.preserve_completed:
            # 保留已完成的步骤
            completed_steps = [s for s in plan.steps if s.status == "completed"]
            remaining_goal = self._derive_remaining_goal(plan, feedback)
            new_steps = self._decompose_goal(remaining_goal, context or {})

            # 重新编号
            offset = len(completed_steps)
            for i, step in enumerate(new_steps):
                step.id = offset + i

            all_steps = completed_steps + new_steps
        else:
            # 完全重新规划
            all_steps = self._decompose_goal(plan.goal, context or {})

        new_plan = Plan(goal=plan.goal, steps=all_steps)
        self._plan_history.append(new_plan)

        logger.info(f"重规划完成: {len(all_steps)} 个步骤")
        return new_plan

    def _decompose_goal(self, goal: str, context: dict[str, Any]) -> list[PlanStep]:
        """
        将目标分解为步骤。

        这是一个启发式的分解方法，根据目标的特征生成合理的步骤。
        """
        steps = []

        # 基于关键词的启发式分解
        keywords_steps = {
            "分析": ["收集相关信息", "进行深入分析", "总结分析结果"],
            "研究": ["收集背景资料", "调研现有方案", "对比分析", "得出结论"],
            "开发": ["需求分析", "方案设计", "核心实现", "测试验证", "文档编写"],
            "审查": ["代码阅读", "问题识别", "质量评估", "改进建议"],
            "优化": ["性能分析", "瓶颈识别", "方案设计", "实施优化", "效果验证"],
        }

        # 匹配关键词
        matched = False
        for keyword, template_steps in keywords_steps.items():
            if keyword in goal:
                for i, desc in enumerate(template_steps):
                    deps = [i - 1] if i > 0 else []
                    steps.append(PlanStep(id=i, description=desc, dependencies=deps))
                matched = True
                break

        if not matched:
            # 通用分解：分析 -> 执行 -> 总结
            steps = [
                PlanStep(id=0, description=f"分析任务: {goal}"),
                PlanStep(id=1, description="执行核心工作", dependencies=[0]),
                PlanStep(id=2, description="总结和验证结果", dependencies=[1]),
            ]

        return steps

    def _analyze_feedback(self, feedback: str, plan: Plan) -> dict[str, Any]:
        """分析执行反馈"""
        analysis = {
            "is_error": any(kw in feedback.lower() for kw in ["error", "失败", "错误", "exception"]),
            "is_success": any(kw in feedback.lower() for kw in ["成功", "success", "完成"]),
            "needs_replan": False,
            "failed_step": None,
        }

        # 找出失败的步骤
        for step in plan.steps:
            if step.status == "failed":
                analysis["needs_replan"] = True
                analysis["failed_step"] = step.id
                break

        if analysis["is_error"] and not analysis["is_success"]:
            analysis["needs_replan"] = True

        return analysis

    def _derive_remaining_goal(self, plan: Plan, feedback: str) -> str:
        """根据反馈推导剩余目标"""
        completed = [s for s in plan.steps if s.status == "completed"]
        if completed:
            completed_desc = ", ".join(s.description for s in completed)
            return f"在已完成'{completed_desc}'的基础上，继续完成'{plan.goal}'。反馈: {feedback}"
        return f"{plan.goal}。反馈: {feedback}"

    @property
    def replan_count(self) -> int:
        """重规划次数"""
        return self._replan_count

    @property
    def plan_history(self) -> list[Plan]:
        """计划历史"""
        return self._plan_history.copy()
