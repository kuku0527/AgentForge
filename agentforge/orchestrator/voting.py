"""投票编排器

多Agent投票模式，通过多数决达成共识。
适用于需要集体决策的场景。
"""

from __future__ import annotations

import logging
from collections import Counter
from typing import Any

from agentforge.core.agent import Agent
from agentforge.orchestrator.base import OrchestrationResult, Orchestrator

logger = logging.getLogger(__name__)


class VotingOrchestrator(Orchestrator):
    """
    投票编排器。

    每个Agent独立给出答案或建议，然后通过投票机制
    选出最终结果。

    投票策略：
    - majority: 简单多数决
    - weighted: 加权投票（可为不同Agent设置不同权重）
    - unanimous: 一致同意

    适用场景：
    - 分类/判断任务
    - 需要集体智慧的决策
    - 验证某个结论的可靠性

    Attributes:
        voting_strategy: 投票策略
        agent_weights: Agent权重（用于加权投票）
    """

    def __init__(
        self,
        name: str = "voting",
        voting_strategy: str = "majority",
        agent_weights: dict[str, float] | None = None,
    ) -> None:
        super().__init__(name=name)
        self.voting_strategy = voting_strategy
        self.agent_weights = agent_weights or {}

    async def orchestrate(self, task: str, context: dict[str, Any] | None = None) -> OrchestrationResult:
        """
        执行投票编排。

        Args:
            task: 投票主题/任务
            context: 额外上下文

        Returns:
            编排结果，包含投票统计和最终决定
        """
        if not self._agents:
            return OrchestrationResult(
                success=False,
                final_output="没有注册任何Agent",
            )

        shared_context = self._prepare_context(task, context)

        logger.info(f"投票编排开始: {len(self._agents)} 个Agent, 策略: {self.voting_strategy}")

        # 收集所有Agent的投票
        votes = await self._collect_votes(task, shared_context)

        # 统计投票
        vote_result = self._tally_votes(votes)

        # 生成最终输出
        final_output = self._generate_decision(task, votes, vote_result)

        logger.info(f"投票编排完成: {vote_result}")

        return OrchestrationResult(
            success=True,
            results=vote_result,
            final_output=final_output,
            agent_outputs=votes,
        )

    async def _collect_votes(self, task: str, context: dict[str, Any]) -> dict[str, str]:
        """收集所有Agent的投票"""
        votes = {}

        for agent in self._agents:
            prompt = (
                f"{task}\n\n"
                f"请给出你的明确回答。如果你需要选择一个选项，请直接说出选项名称。"
                f"如果你需要给出建议，请简洁地表达你的核心观点。"
            )

            try:
                output = await agent.run(prompt, context)
                votes[agent.name] = output
                logger.debug(f"{agent.name} 投票: {output[:100]}...")
            except Exception as e:
                logger.error(f"Agent '{agent.name}' 投票失败: {e}")
                votes[agent.name] = f"投票失败: {e}"

        return votes

    def _tally_votes(self, votes: dict[str, str]) -> dict[str, Any]:
        """
        统计投票结果。

        Args:
            votes: Agent名称到投票内容的映射

        Returns:
            投票统计结果
        """
        # 提取每个投票的核心内容
        vote_values = []
        for agent_name, vote_content in votes.items():
            # 简单提取：取第一行或前50个字符作为投票值
            core_value = vote_content.split("\n")[0][:50].strip()
            vote_values.append(core_value)

        # 统计票数
        vote_counts = Counter(vote_values)

        # 根据策略决定结果
        if self.voting_strategy == "majority":
            # 简单多数决
            if vote_counts:
                winner, winner_count = vote_counts.most_common(1)[0]
                is_decisive = winner_count > len(votes) / 2
            else:
                winner = "无结果"
                winner_count = 0
                is_decisive = False

        elif self.voting_strategy == "weighted":
            # 加权投票
            weighted_scores: dict[str, float] = {}
            for agent_name, vote_content in votes.items():
                weight = self.agent_weights.get(agent_name, 1.0)
                core_value = vote_content.split("\n")[0][:50].strip()
                weighted_scores[core_value] = weighted_scores.get(core_value, 0) + weight

            if weighted_scores:
                winner = max(weighted_scores, key=lambda k: weighted_scores[k])
                winner_count = sum(1 for v in vote_values if v == winner)
                is_decisive = weighted_scores[winner] > sum(weighted_scores.values()) / 2
            else:
                winner = "无结果"
                winner_count = 0
                is_decisive = False

        elif self.voting_strategy == "unanimous":
            # 一致同意
            unique_votes = set(vote_values)
            if len(unique_votes) == 1:
                winner = vote_values[0]
                winner_count = len(votes)
                is_decisive = True
            else:
                winner = "未达成一致"
                winner_count = 0
                is_decisive = False
        else:
            winner = vote_counts.most_common(1)[0][0] if vote_counts else "无结果"
            winner_count = vote_counts.most_common(1)[0][1] if vote_counts else 0
            is_decisive = winner_count > len(votes) / 2

        return {
            "winner": winner,
            "winner_votes": winner_count,
            "total_votes": len(votes),
            "is_decisive": is_decisive,
            "vote_distribution": dict(vote_counts),
            "strategy": self.voting_strategy,
        }

    def _generate_decision(
        self,
        task: str,
        votes: dict[str, str],
        vote_result: dict[str, Any],
    ) -> str:
        """生成决策报告"""
        parts = ["=== 投票结果 ===\n"]

        # 投票统计
        parts.append(f"投票策略: {vote_result['strategy']}")
        parts.append(f"总票数: {vote_result['total_votes']}")
        parts.append(f"获胜选项: {vote_result['winner']}")
        parts.append(f"获胜票数: {vote_result['winner_votes']}")
        parts.append(f"决定性: {'是' if vote_result['is_decisive'] else '否'}")

        # 票数分布
        parts.append("\n票数分布:")
        for option, count in vote_result.get("vote_distribution", {}).items():
            parts.append(f"  - {option}: {count}票")

        # 各Agent投票详情
        parts.append("\n各Agent投票:")
        for agent_name, vote in votes.items():
            vote_preview = vote[:100] + "..." if len(vote) > 100 else vote
            parts.append(f"  [{agent_name}]: {vote_preview}")

        # 决策
        parts.append(f"\n=== 最终决策 ===")
        parts.append(f"根据{vote_result['strategy']}投票策略，")
        if vote_result["is_decisive"]:
            parts.append(f"最终决定: {vote_result['winner']}")
        else:
            parts.append(f"投票结果不明确，获胜选项为: {vote_result['winner']}（仅供参考）")

        return "\n".join(parts)
