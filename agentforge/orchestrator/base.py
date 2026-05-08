"""编排器接口

定义编排器的抽象基类，用于协调多个Agent的协作。
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from agentforge.core.agent import Agent
from agentforge.core.bus import MessageBus

logger = logging.getLogger(__name__)


class OrchestrationResult(BaseModel):
    """编排执行结果"""
    success: bool
    results: dict[str, Any] = {}
    final_output: str = ""
    agent_outputs: dict[str, str] = {}
    metadata: dict[str, Any] = {}

    class Config:
        arbitrary_types_allowed = True


class Orchestrator(ABC):
    """
    编排器抽象基类。

    编排器负责协调多个Agent的协作，决定执行顺序、
    信息流动和结果汇总方式。

    支持的编排模式：
    - Sequential: 串行执行，前一个Agent的输出作为后一个的输入
    - Parallel: 并行执行多个Agent，汇总结果
    - Debate: 多Agent辩论，迭代改进
    - Voting: 多Agent投票，多数决
    """

    def __init__(self, name: str = "orchestrator") -> None:
        self.name = name
        self._agents: list[Agent] = []
        self.bus = MessageBus()

    def add_agent(self, agent: Agent) -> None:
        """
        添加参与编排的Agent。

        Args:
            agent: Agent实例
        """
        # 确保Agent使用同一消息总线
        agent.bus = self.bus
        self.bus.register_agent(agent.name, agent._handle_message)
        self._agents.append(agent)
        logger.info(f"编排器 '{self.name}' 添加Agent: {agent.name}")

    def add_agents(self, agents: list[Agent]) -> None:
        """批量添加Agent"""
        for agent in agents:
            self.add_agent(agent)

    @abstractmethod
    async def orchestrate(self, task: str, context: dict[str, Any] | None = None) -> OrchestrationResult:
        """
        执行编排。

        Args:
            task: 任务描述
            context: 额外上下文

        Returns:
            编排结果
        """
        ...

    def _prepare_context(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """准备共享上下文"""
        ctx = context.copy() if context else {}
        ctx["task"] = task
        ctx["agents"] = [a.name for a in self._agents]
        return ctx

    @property
    def agent_count(self) -> int:
        """参与编排的Agent数量"""
        return len(self._agents)

    def get_agent(self, name: str) -> Agent | None:
        """按名称获取Agent"""
        for agent in self._agents:
            if agent.name == name:
                return agent
        return None
