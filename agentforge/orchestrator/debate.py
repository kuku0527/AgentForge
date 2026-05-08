"""辩论编排器

多Agent辩论模式，通过迭代辩论改进结果。
每个Agent提出观点，其他Agent进行质疑和改进。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.orchestrator.base import OrchestrationResult, Orchestrator

logger = logging.getLogger(__name__)


class DebateOrchestrator(Orchestrator):
    """
    辩论编排器。

    通过多轮辩论让Agent互相质疑和改进，最终达成更好的结果。

    工作流程：
    1. 每个Agent提出初始观点
    2. 所有Agent对其他Agent的观点进行评价和质疑
    3. 每个Agent根据反馈改进自己的观点
    4. 重复多轮，直到达成共识或达到最大轮次

    适用场景：
    - 需要多角度审视的复杂问题
    - 需要批判性思维的决策
    - 需要迭代改进的创意任务

    Attributes:
        max_rounds: 最大辩论轮次
        consensus_threshold: 共识阈值（0-1）
    """

    def __init__(
        self,
        name: str = "debate",
        max_rounds: int = 3,
        consensus_threshold: float = 0.8,
    ) -> None:
        super().__init__(name=name)
        self.max_rounds = max_rounds
        self.consensus_threshold = consensus_threshold
        self._debate_history: list[dict[str, str]] = []

    async def orchestrate(self, task: str, context: dict[str, Any] | None = None) -> OrchestrationResult:
        """
        执行辩论编排。

        Args:
            task: 辩论主题/任务
            context: 额外上下文

        Returns:
            编排结果，包含辩论过程和最终共识
        """
        if len(self._agents) < 2:
            return OrchestrationResult(
                success=False,
                final_output="辩论模式需要至少2个Agent",
            )

        shared_context = self._prepare_context(task, context)
        self._debate_history.clear()

        logger.info(f"辩论编排开始: {len(self._agents)} 个Agent, 最多{self.max_rounds}轮")

        # 第一轮：提出初始观点
        initial_positions = await self._gather_initial_positions(task, shared_context)
        self._debate_history.append({"round": "initial", **initial_positions})

        current_positions = initial_positions

        # 辩论轮次
        for round_num in range(1, self.max_rounds + 1):
            logger.info(f"辩论第 {round_num}/{self.max_rounds} 轮")

            # 每个Agent评价其他Agent的观点
            critiques = await self._gather_critiques(task, current_positions, shared_context)

            # 每个Agent根据反馈改进观点
            refined_positions = await self._refine_positions(task, current_positions, critiques, shared_context)

            self._debate_history.append({
                "round": f"round_{round_num}",
                "positions": refined_positions,
                "critiques": critiques,
            })

            # 检查是否达成共识
            if self._check_consensus(refined_positions):
                logger.info(f"第 {round_num} 轮达成共识")
                break

            current_positions = refined_positions

        # 汇总最终结果
        final_output = self._synthesize_result(current_positions)

        logger.info("辩论编排完成")

        return OrchestrationResult(
            success=True,
            results={
                "rounds": len(self._debate_history),
                "consensus_reached": self._check_consensus(current_positions),
            },
            final_output=final_output,
            agent_outputs=current_positions,
            metadata={"debate_history": self._debate_history},
        )

    async def _gather_initial_positions(self, task: str, context: dict[str, Any]) -> dict[str, str]:
        """收集所有Agent的初始观点"""
        positions = {}
        for agent in self._agents:
            prompt = f"请对以下问题提出你的观点和分析:\n{task}"
            output = await agent.run(prompt, context)
            positions[agent.name] = output
            logger.debug(f"{agent.name} 初始观点: {output[:100]}...")
        return positions

    async def _gather_critiques(
        self,
        task: str,
        positions: dict[str, str],
        context: dict[str, Any],
    ) -> dict[str, dict[str, str]]:
        """收集所有Agent对其他Agent观点的评价"""
        critiques: dict[str, dict[str, str]] = {}

        for agent in self._agents:
            agent_critiques = {}
            for other_name, other_position in positions.items():
                if other_name == agent.name:
                    continue

                prompt = (
                    f"任务: {task}\n\n"
                    f"以下是{other_name}的观点:\n{other_position}\n\n"
                    f"请从你的专业角度评价这个观点，指出优点和不足，提出改进建议。"
                )

                critique = await agent.run(prompt, context)
                agent_critiques[other_name] = critique

            critiques[agent.name] = agent_critiques

        return critiques

    async def _refine_positions(
        self,
        task: str,
        positions: dict[str, str],
        critiques: dict[str, dict[str, str]],
        context: dict[str, Any],
    ) -> dict[str, str]:
        """根据反馈改进观点"""
        refined = {}

        for agent in self._agents:
            # 收集其他Agent对当前Agent的评价
            feedback_parts = []
            for other_name, agent_critiques in critiques.items():
                if agent.name in agent_critiques:
                    feedback_parts.append(f"{other_name}的评价: {agent_critiques[agent.name]}")

            feedback = "\n".join(feedback_parts)

            prompt = (
                f"任务: {task}\n\n"
                f"你之前的观点:\n{positions[agent.name]}\n\n"
                f"其他人的反馈:\n{feedback}\n\n"
                f"请根据反馈改进你的观点，保留合理的部分，修正不足之处。"
            )

            refined_output = await agent.run(prompt, context)
            refined[agent.name] = refined_output

        return refined

    def _check_consensus(self, positions: dict[str, str]) -> bool:
        """检查是否达成共识（简单的文本相似度）"""
        if len(positions) < 2:
            return True

        # 提取关键观点
        all_keywords = []
        for position in positions.values():
            words = set(position.lower().split())
            # 过滤常见词
            stop_words = {"的", "是", "在", "了", "和", "与", "或", "这", "那", "我", "你", "他"}
            keywords = words - stop_words
            all_keywords.append(keywords)

        # 计算关键词重叠度
        if not all_keywords:
            return False

        common = all_keywords[0]
        for kw_set in all_keywords[1:]:
            common = common & kw_set

        total = set()
        for kw_set in all_keywords:
            total = total | kw_set

        if not total:
            return False

        overlap_ratio = len(common) / len(total)
        return overlap_ratio >= self.consensus_threshold

    def _synthesize_result(self, positions: dict[str, str]) -> str:
        """综合各Agent观点生成最终结果"""
        parts = ["=== 辩论总结 ===\n"]

        for agent_name, position in positions.items():
            parts.append(f"【{agent_name}的观点】")
            # 截取关键内容
            if len(position) > 500:
                parts.append(position[:500] + "...")
            else:
                parts.append(position)
            parts.append("")

        # 综合分析
        parts.append("=== 综合结论 ===")
        parts.append(f"经过{len(self._debate_history)}轮辩论，{len(self._agents)}位Agent参与讨论。")

        return "\n".join(parts)
