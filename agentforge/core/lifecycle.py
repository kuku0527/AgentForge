"""生命周期管理

管理Agent的生命周期状态转换，包括初始化、运行、暂停、恢复和销毁。
"""

from __future__ import annotations

import asyncio
import logging
from enum import Enum
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from agentforge.core.agent import Agent

logger = logging.getLogger(__name__)


class AgentState(str, Enum):
    """Agent生命周期状态"""
    CREATED = "created"         # 已创建，未初始化
    INITIALIZING = "initializing"  # 正在初始化
    READY = "ready"             # 就绪，等待任务
    RUNNING = "running"         # 正在执行任务
    PAUSED = "paused"           # 已暂停
    ERROR = "error"             # 出错
    STOPPED = "stopped"         # 已停止


class AgentMetrics(BaseModel):
    """Agent运行指标"""
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    total_think_time: float = 0.0
    total_act_time: float = 0.0
    total_observe_time: float = 0.0
    messages_sent: int = 0
    messages_received: int = 0
    tool_calls: int = 0

    @property
    def success_rate(self) -> float:
        """任务成功率"""
        if self.total_tasks == 0:
            return 0.0
        return self.completed_tasks / self.total_tasks

    @property
    def avg_think_time(self) -> float:
        """平均思考时间"""
        if self.total_tasks == 0:
            return 0.0
        return self.total_think_time / self.total_tasks


class LifecycleManager:
    """
    Agent生命周期管理器。

    负责管理Agent的状态转换、指标收集和生命周期钩子。
    确保Agent在正确的状态下执行操作。

    Attributes:
        agent: 被管理的Agent实例
        state: 当前状态
        metrics: 运行指标
    """

    def __init__(self, agent: Agent) -> None:
        self.agent = agent
        self.state = AgentState.CREATED
        self.metrics = AgentMetrics()
        self._state_history: list[tuple[AgentState, float]] = []
        self._lock = asyncio.Lock()
        self._paused_event = asyncio.Event()
        self._paused_event.set()  # 初始未暂停

    async def initialize(self) -> None:
        """初始化Agent，执行必要的准备工作"""
        if self.state != AgentState.CREATED:
            raise RuntimeError(f"无法从状态 {self.state.value} 初始化")

        await self._transition(AgentState.INITIALIZING)
        try:
            # 调用Agent的初始化钩子
            if hasattr(self.agent, "on_initialize"):
                await self.agent.on_initialize()
            await self._transition(AgentState.READY)
            logger.info(f"Agent '{self.agent.name}' 初始化完成")
        except Exception as e:
            await self._transition(AgentState.ERROR)
            raise RuntimeError(f"Agent初始化失败: {e}") from e

    async def start_task(self) -> None:
        """开始执行任务"""
        if self.state not in (AgentState.READY, AgentState.PAUSED):
            raise RuntimeError(f"无法从状态 {self.state.value} 开始任务")

        if self.state == AgentState.PAUSED:
            await self.resume()

        await self._transition(AgentState.RUNNING)
        self.metrics.total_tasks += 1

    async def complete_task(self, success: bool = True) -> None:
        """完成任务"""
        if success:
            self.metrics.completed_tasks += 1
        else:
            self.metrics.failed_tasks += 1
        await self._transition(AgentState.READY)

    async def pause(self) -> None:
        """暂停Agent"""
        if self.state != AgentState.RUNNING:
            raise RuntimeError(f"无法从状态 {self.state.value} 暂停")
        self._paused_event.clear()
        await self._transition(AgentState.PAUSED)
        logger.info(f"Agent '{self.agent.name}' 已暂停")

    async def resume(self) -> None:
        """恢复Agent"""
        if self.state != AgentState.PAUSED:
            raise RuntimeError(f"无法从状态 {self.state.value} 恢复")
        self._paused_event.set()
        await self._transition(AgentState.RUNNING)
        logger.info(f"Agent '{self.agent.name}' 已恢复")

    async def stop(self) -> None:
        """停止Agent"""
        if hasattr(self.agent, "on_stop"):
            await self.agent.on_stop()
        self._paused_event.set()  # 解除暂停阻塞
        await self._transition(AgentState.STOPPED)
        logger.info(f"Agent '{self.agent.name}' 已停止")

    async def wait_if_paused(self) -> None:
        """如果Agent处于暂停状态，等待恢复"""
        await self._paused_event.wait()

    async def _transition(self, new_state: AgentState) -> None:
        """执行状态转换"""
        async with self._lock:
            old_state = self.state
            self.state = new_state
            import time
            self._state_history.append((new_state, time.time()))
            logger.debug(f"Agent '{self.agent.name}' 状态: {old_state.value} -> {new_state.value}")

    def record_time(self, phase: str, duration: float) -> None:
        """记录各阶段耗时"""
        if phase == "think":
            self.metrics.total_think_time += duration
        elif phase == "act":
            self.metrics.total_act_time += duration
        elif phase == "observe":
            self.metrics.total_observe_time += duration

    def get_summary(self) -> dict[str, Any]:
        """获取Agent运行摘要"""
        return {
            "agent": self.agent.name,
            "state": self.state.value,
            "metrics": self.metrics.model_dump(),
            "state_transitions": len(self._state_history),
        }
