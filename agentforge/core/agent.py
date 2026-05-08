"""Agent基类

定义Agent的核心抽象，实现ReAct（Reasoning + Acting）三阶段循环：
- Think: 分析当前状态，制定下一步计划
- Act: 执行具体动作（调用工具、生成文本等）
- Observe: 观察执行结果，更新内部状态
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from agentforge.core.bus import MessageBus
from agentforge.core.lifecycle import AgentState, LifecycleManager
from agentforge.core.message import Message, MessageType
from agentforge.memory.base import Memory
from agentforge.memory.short_term import ShortTermMemory
from agentforge.memory.working import WorkingMemory
from agentforge.tools.base import Tool
from agentforge.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class AgentConfig(BaseModel):
    """Agent配置"""
    name: str
    description: str = ""
    system_prompt: str = ""
    max_iterations: int = 10
    max_tool_calls: int = 5
    verbose: bool = False
    temperature: float = 0.7


class Agent(ABC):
    """
    Agent抽象基类，实现ReAct三阶段循环。

    所有自定义Agent都需要继承此类并实现think()、act()和observe()方法。

    设计理念：
    - Think阶段：Agent分析当前任务状态，结合记忆和上下文，决定下一步行动
    - Act阶段：执行具体动作，如调用工具、生成文本、发送消息
    - Observe阶段：观察动作的结果，更新记忆，决定是否继续循环

    Attributes:
        name: Agent名称
        config: Agent配置
        memory: 短期记忆系统
        working_memory: 工作记忆（推理过程暂存）
        tool_registry: 工具注册表
        bus: 消息总线
        lifecycle: 生命周期管理器
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        system_prompt: str = "",
        memory: Memory | None = None,
        bus: MessageBus | None = None,
        tools: list[Tool] | None = None,
        max_iterations: int = 10,
        verbose: bool = False,
    ) -> None:
        self.config = AgentConfig(
            name=name,
            description=description,
            system_prompt=system_prompt,
            max_iterations=max_iterations,
            verbose=verbose,
        )
        self.name = name

        # 记忆系统
        self.memory: Memory = memory or ShortTermMemory()
        self.working_memory = WorkingMemory()

        # 工具系统
        self.tool_registry = ToolRegistry()
        if tools:
            for tool in tools:
                self.tool_registry.register(tool)

        # 消息总线
        self.bus = bus or MessageBus()
        self.bus.register_agent(self.name, self._handle_message)

        # 生命周期
        self.lifecycle = LifecycleManager(self)

        # 消息队列
        self._inbox: list[Message] = []
        self._pending_response: Message | None = None

    async def _handle_message(self, message: Message) -> None:
        """处理接收到的消息"""
        self._inbox.append(message)
        self.lifecycle.metrics.messages_received += 1
        logger.debug(f"[{self.name}] 收到消息: {message}")

    async def run(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        执行任务的主循环。

        实现ReAct循环：Think -> Act -> Observe，直到任务完成或达到最大迭代次数。

        Args:
            task: 任务描述
            context: 额外上下文信息

        Returns:
            任务执行结果
        """
        # 初始化
        if self.lifecycle.state == AgentState.CREATED:
            await self.lifecycle.initialize()

        await self.lifecycle.start_task()

        # 将任务写入记忆
        self.memory.add(Message(
            type=MessageType.TASK,
            sender="system",
            content=task,
            metadata=context or {},
        ))

        iteration = 0
        final_result = ""

        try:
            while iteration < self.config.max_iterations:
                # 检查暂停状态
                await self.lifecycle.wait_if_paused()

                iteration += 1
                if self.config.verbose:
                    logger.info(f"[{self.name}] === 迭代 {iteration}/{self.config.max_iterations} ===")

                # Think: 思考下一步
                think_start = time.time()
                thought = await self.think(task, context)
                think_duration = time.time() - think_start
                self.lifecycle.record_time("think", think_duration)
                self.working_memory.set("current_thought", thought)

                if self.config.verbose:
                    logger.info(f"[{self.name}] Think: {thought}")

                # Act: 执行动作
                act_start = time.time()
                action_result = await self.act(thought, task, context)
                act_duration = time.time() - act_start
                self.lifecycle.record_time("act", act_duration)

                if self.config.verbose:
                    logger.info(f"[{self.name}] Act: {str(action_result)[:200]}")

                # Observe: 观察结果
                obs_start = time.time()
                observation = await self.observe(thought, action_result, task)
                obs_duration = time.time() - obs_start
                self.lifecycle.record_time("observe", obs_duration)

                # 记录到记忆
                self.memory.add(Message(
                    type=MessageType.RESULT,
                    sender=self.name,
                    content={
                        "iteration": iteration,
                        "thought": thought,
                        "action": str(action_result)[:500],
                        "observation": observation,
                    },
                ))

                if self.config.verbose:
                    logger.info(f"[{self.name}] Observe: {observation}")

                # 检查是否完成
                if self._is_task_complete(observation):
                    final_result = observation
                    break

                final_result = observation

            await self.lifecycle.complete_task(success=True)
            return final_result

        except Exception as e:
            await self.lifecycle.complete_task(success=False)
            logger.error(f"[{self.name}] 任务执行失败: {e}")
            return f"任务执行失败: {e}"

    @abstractmethod
    async def think(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        Think阶段：分析当前状态，制定下一步计划。

        Args:
            task: 原始任务描述
            context: 额外上下文

        Returns:
            思考结果/计划
        """
        ...

    @abstractmethod
    async def act(self, thought: str, task: str, context: dict[str, Any] | None = None) -> Any:
        """
        Act阶段：根据思考结果执行具体动作。

        Args:
            thought: Think阶段的输出
            task: 原始任务描述
            context: 额外上下文

        Returns:
            动作执行结果
        """
        ...

    @abstractmethod
    async def observe(self, thought: str, action_result: Any, task: str) -> str:
        """
        Observe阶段：观察动作结果，更新状态。

        Args:
            thought: Think阶段的输出
            action_result: Act阶段的输出
            task: 原始任务描述

        Returns:
            观察结果/总结
        """
        ...

    def _is_task_complete(self, observation: str) -> bool:
        """
        判断任务是否完成。子类可以覆盖此方法提供更精确的判断。

        Args:
            observation: 观察结果

        Returns:
            是否完成
        """
        complete_markers = ["任务完成", "DONE", "完成", "已解决", "任务已完成"]
        return any(marker in observation for marker in complete_markers)

    async def send_message(self, receiver: str, content: Any, msg_type: MessageType = MessageType.TEXT, topic: str = "default") -> None:
        """发送消息给其他Agent"""
        msg = Message(
            type=msg_type,
            sender=self.name,
            receiver=receiver,
            topic=topic,
            content=content,
        )
        await self.bus.publish(msg)
        self.lifecycle.metrics.messages_sent += 1

    async def broadcast(self, content: Any, topic: str = "default") -> None:
        """广播消息给所有订阅者"""
        msg = Message(
            type=MessageType.BROADCAST,
            sender=self.name,
            topic=topic,
            content=content,
        )
        await self.bus.publish(msg)
        self.lifecycle.metrics.messages_sent += 1

    def use_tool(self, tool_name: str, **kwargs: Any) -> Any:
        """
        调用注册的工具。

        Args:
            tool_name: 工具名称
            **kwargs: 工具参数

        Returns:
            工具执行结果
        """
        self.lifecycle.metrics.tool_calls += 1
        return self.tool_registry.execute(tool_name, **kwargs)

    def get_memory_context(self, limit: int = 10) -> list[dict[str, Any]]:
        """获取记忆上下文，用于注入到提示词"""
        messages = self.memory.retrieve(limit=limit)
        return [
            {
                "role": "user" if m.sender != self.name else "assistant",
                "content": str(m.content),
            }
            for m in messages
        ]

    def reset(self) -> None:
        """重置Agent状态"""
        self.memory.clear()
        self.working_memory.clear()
        self._inbox.clear()

    async def on_initialize(self) -> None:
        """初始化钩子，子类可以覆盖"""
        pass

    async def on_stop(self) -> None:
        """停止钩子，子类可以覆盖"""
        pass

    def __repr__(self) -> str:
        return f"Agent(name='{self.name}', state={self.lifecycle.state.value})"
