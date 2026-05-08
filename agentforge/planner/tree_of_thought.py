"""Tree of Thought搜索规划器

实现Tree of Thought (ToT) 搜索策略：
多路径探索、评估、回溯和剪枝。
"""

from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

from agentforge.planner.base import Plan, PlanStep, Planner

logger = logging.getLogger(__name__)


class ThoughtNode(BaseModel):
    """思维树节点"""
    id: int
    content: str
    parent_id: int | None = None
    children_ids: list[int] = []
    score: float = 0.0
    depth: int = 0
    is_pruned: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class TreeOfThoughtState(BaseModel):
    """ToT搜索状态"""
    nodes: list[ThoughtNode] = []
    best_path: list[int] = []
    current_best_score: float = float("-inf")


class TreeOfThoughtPlanner(Planner):
    """
    Tree of Thought (ToT) 规划器。

    核心思想：不是线性地思考，而是像下棋一样，探索多个可能的思路分支，
    评估每个分支的前景，选择最有希望的路径继续深入。

    工作流程：
    1. 从初始状态开始，生成多个候选思路（分支）
    2. 对每个思路进行评估打分
    3. 选择得分最高的思路继续扩展
    4. 如果某个分支走不通，回溯到上一个决策点
    5. 重复直到找到满意的解决方案

    适用场景：
    - 需要创造性解决方案的问题
    - 存在多种可能路径的复杂问题
    - 需要权衡多个因素的决策问题

    Attributes:
        max_depth: 最大搜索深度
        max_breadth: 每层最大分支数
        score_threshold: 剪枝阈值
    """

    def __init__(
        self,
        max_depth: int = 5,
        max_breadth: int = 3,
        score_threshold: float = 0.3,
    ) -> None:
        self.max_depth = max_depth
        self.max_breadth = max_breadth
        self.score_threshold = score_threshold
        self._state = TreeOfThoughtState()
        self._node_counter = 0

    async def create_plan(self, goal: str, context: dict[str, Any] | None = None) -> Plan:
        """
        使用ToT搜索创建计划。

        Args:
            goal: 任务目标
            context: 上下文信息

        Returns:
            最优执行计划
        """
        self._state = TreeOfThoughtState()
        self._node_counter = 0

        # 创建根节点
        root = self._create_node(content=f"目标: {goal}", depth=0)

        # 执行ToT搜索
        best_path = await self._tot_search(root, goal, context or {})

        # 将最优路径转换为计划步骤
        steps = self._path_to_steps(best_path)
        plan = Plan(goal=goal, steps=steps)

        logger.info(f"ToT规划完成: 搜索了 {len(self._state.nodes)} 个节点")
        return plan

    async def replan(self, plan: Plan, feedback: str, context: dict[str, Any] | None = None) -> Plan:
        """
        使用ToT重新规划。

        Args:
            plan: 当前计划
            feedback: 执行反馈
            context: 上下文

        Returns:
            新的执行计划
        """
        # 在原有计划基础上重新搜索
        new_goal = f"{plan.goal}（之前的尝试有反馈: {feedback}）"
        return await self.create_plan(new_goal, context)

    async def _tot_search(self, root: ThoughtNode, goal: str, context: dict[str, Any]) -> list[ThoughtNode]:
        """
        执行Tree of Thought搜索。

        使用广度优先 + 评估剪枝的策略搜索最优路径。
        """
        current_layer = [root]

        for depth in range(1, self.max_depth + 1):
            all_candidates: list[ThoughtNode] = []

            # 扩展当前层的每个节点
            for node in current_layer:
                if node.is_pruned:
                    continue
                children = self._generate_thoughts(node, goal, context, depth)
                all_candidates.extend(children)

            if not all_candidates:
                break

            # 评估所有候选节点
            for candidate in all_candidates:
                candidate.score = self._evaluate_thought(candidate, goal, context)

            # 按得分排序，保留top-k
            all_candidates.sort(key=lambda n: n.score, reverse=True)
            pruned = all_candidates[:self.max_breadth]

            # 剪枝低分节点
            for candidate in all_candidates[self.max_breadth:]:
                candidate.is_pruned = True

            # 更新最佳路径
            if pruned and pruned[0].score > self._state.current_best_score:
                self._state.current_best_score = pruned[0].score
                self._state.best_path = self._trace_path(pruned[0])

            current_layer = pruned

            # 如果找到足够好的解，提前终止
            if self._state.current_best_score > 0.9:
                logger.info(f"在深度 {depth} 找到高质量解，提前终止搜索")
                break

        # 返回最佳路径
        if self._state.best_path:
            return [self._state.nodes[node_id] for node_id in self._state.best_path]
        # 回退：返回得分最高的叶节点路径
        best_leaf = max(self._state.nodes, key=lambda n: n.score, default=root)
        path_ids = self._trace_path(best_leaf)
        return [self._state.nodes[nid] for nid in path_ids]

    def _create_node(self, content: str, depth: int, parent_id: int | None = None) -> ThoughtNode:
        """创建新节点"""
        node = ThoughtNode(
            id=self._node_counter,
            content=content,
            depth=depth,
            parent_id=parent_id,
        )
        self._node_counter += 1
        self._state.nodes.append(node)

        # 更新父节点的children
        if parent_id is not None and 0 <= parent_id < len(self._state.nodes):
            self._state.nodes[parent_id].children_ids.append(node.id)

        return node

    def _generate_thoughts(
        self, node: ThoughtNode, goal: str, context: dict[str, Any], depth: int
    ) -> list[ThoughtNode]:
        """
        从当前节点生成多个候选思路。

        基于启发式规则生成多样化的思路分支。
        """
        thoughts = []

        # 思路模板：不同的思考角度
        templates = [
            f"从技术实现角度: 在'{node.content}'的基础上，下一步进行具体的技术方案设计",
            f"从用户体验角度: 考虑'{node.content}'的用户影响，优化用户交互流程",
            f"从风险控制角度: 分析'{node.content}'的潜在风险，制定应对策略",
            f"从效率优化角度: 找到'{node.content}'中可以并行或简化的部分",
            f"从创新探索角度: 尝试'{node.content}'的非常规解决方案",
        ]

        for i in range(min(self.max_breadth, len(templates))):
            thought_content = templates[i].format() if '{}' in templates[i] else templates[i]
            child = self._create_node(
                content=thought_content,
                depth=depth,
                parent_id=node.id,
            )
            thoughts.append(child)

        return thoughts

    def _evaluate_thought(self, node: ThoughtNode, goal: str, context: dict[str, Any]) -> float:
        """
        评估思维节点的质量。

        使用多个维度进行评估：
        - 相关性：与目标的相关程度
        - 可行性：实际执行的可行性
        - 创新性：方案的创新程度
        - 完整性：考虑的全面性
        """
        score = 0.0

        # 相关性：检查内容与目标的关键词重叠
        goal_keywords = set(goal.lower().split())
        content_keywords = set(node.content.lower().split())
        overlap = len(goal_keywords & content_keywords)
        relevance = min(overlap / max(len(goal_keywords), 1), 1.0)
        score += relevance * 0.4

        # 深度奖励：更深层的探索（但不要太深）
        depth_bonus = 1.0 - abs(node.depth - 3) * 0.1
        score += max(depth_bonus, 0.2) * 0.2

        # 多样性奖励：与兄弟节点的差异性
        if node.parent_id is not None and 0 <= node.parent_id < len(self._state.nodes):
            siblings = self._state.nodes[node.parent_id].children_ids
            sibling_contents = [
                self._state.nodes[sid].content
                for sid in siblings
                if sid != node.id and sid < len(self._state.nodes)
            ]
            if sibling_contents:
                # 简单的差异度量：独特词的比例
                unique_words = set(node.content.lower().split())
                for sc in sibling_contents:
                    unique_words -= set(sc.lower().split())
                diversity = len(unique_words) / max(len(set(node.content.lower().split())), 1)
                score += diversity * 0.2

        # 基础分
        score += 0.2

        return min(max(score, 0.0), 1.0)

    def _trace_path(self, node: ThoughtNode) -> list[int]:
        """从节点回溯到根节点，返回路径"""
        path = []
        current = node
        while current is not None:
            path.append(current.id)
            if current.parent_id is not None and 0 <= current.parent_id < len(self._state.nodes):
                current = self._state.nodes[current.parent_id]
            else:
                break
        path.reverse()
        return path

    def _path_to_steps(self, path: list[ThoughtNode]) -> list[PlanStep]:
        """将思维路径转换为执行步骤"""
        steps = []
        for i, node in enumerate(path):
            deps = [i - 1] if i > 0 else []
            steps.append(PlanStep(
                id=i,
                description=node.content,
                dependencies=deps,
            ))
        return steps

    @property
    def search_stats(self) -> dict[str, Any]:
        """获取搜索统计信息"""
        return {
            "total_nodes": len(self._state.nodes),
            "pruned_nodes": sum(1 for n in self._state.nodes if n.is_pruned),
            "best_score": self._state.current_best_score,
            "best_path_length": len(self._state.best_path),
        }
