"""消息总线

实现发布-订阅模式的异步消息总线，支持广播、点对点和主题订阅。
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable, Coroutine

from pydantic import BaseModel, Field

from agentforge.core.message import Message, MessageType

logger = logging.getLogger(__name__)

# 回调函数类型：接收Message，返回协程
MessageHandler = Callable[[Message], Coroutine[Any, Any, None]]


class Subscription(BaseModel):
    """订阅信息"""
    subscriber: str
    topic: str
    handler_id: str = Field(default_factory=lambda: str(id(object()))[:8])

    class Config:
        arbitrary_types_allowed = True


class MessageBus:
    """
    异步消息总线，实现Agent间通信的核心基础设施。

    支持三种通信模式：
    1. 点对点：sender指定receiver
    2. 主题订阅：subscriber订阅topic，所有该topic的消息都会被推送到
    3. 广播：receiver为None时，所有订阅default topic的Agent都会收到

    Attributes:
        history: 消息历史记录
        _handlers: 主题到处理器的映射
        _agent_handlers: Agent名称到处理器的映射
    """

    def __init__(self, max_history: int = 1000) -> None:
        self._handlers: dict[str, list[MessageHandler]] = defaultdict(list)
        self._agent_handlers: dict[str, MessageHandler] = {}
        self._subscriptions: list[Subscription] = []
        self.history: list[Message] = []
        self.max_history = max_history
        self._lock = asyncio.Lock()

    def subscribe(self, topic: str, handler: MessageHandler, subscriber: str = "") -> None:
        """
        订阅指定主题的消息。

        Args:
            topic: 消息主题
            handler: 消息处理器（异步回调）
            subscriber: 订阅者名称
        """
        self._handlers[topic].append(handler)
        sub = Subscription(subscriber=subscriber, topic=topic)
        self._subscriptions.append(sub)
        logger.info(f"订阅主题 '{topic}': {subscriber or 'anonymous'}")

    def register_agent(self, agent_name: str, handler: MessageHandler) -> None:
        """
        注册Agent的消息处理器，用于接收点对点消息。

        Args:
            agent_name: Agent名称
            handler: 消息处理器
        """
        self._agent_handlers[agent_name] = handler
        # 同时订阅default主题接收广播
        self.subscribe("default", handler, agent_name)
        logger.info(f"注册Agent消息处理器: {agent_name}")

    async def publish(self, message: Message) -> None:
        """
        发布消息到总线。

        根据消息的receiver和topic决定路由：
        - 如果指定了receiver，直接发送给该Agent
        - 否则发送给所有订阅该topic的处理器

        Args:
            message: 要发布的消息
        """
        async with self._lock:
            # 记录历史
            self.history.append(message)
            if len(self.history) > self.max_history:
                self.history = self.history[-self.max_history:]

        logger.debug(f"发布消息: {message}")

        if message.receiver and message.receiver in self._agent_handlers:
            # 点对点消息
            handler = self._agent_handlers[message.receiver]
            try:
                await handler(message)
            except Exception as e:
                logger.error(f"消息处理失败 [{message.receiver}]: {e}")
        else:
            # 主题广播
            handlers = self._handlers.get(message.topic, [])
            tasks = []
            for handler in handlers:
                tasks.append(self._safe_deliver(handler, message))
            if tasks:
                await asyncio.gather(*tasks)

    async def _safe_deliver(self, handler: MessageHandler, message: Message) -> None:
        """安全地投递消息，捕获异常避免影响其他处理器"""
        try:
            await handler(message)
        except Exception as e:
            logger.error(f"消息投递失败: {e}")

    def get_history(
        self,
        topic: str | None = None,
        sender: str | None = None,
        msg_type: MessageType | None = None,
        limit: int = 50,
    ) -> list[Message]:
        """
        获取消息历史，支持过滤。

        Args:
            topic: 按主题过滤
            sender: 按发送者过滤
            msg_type: 按消息类型过滤
            limit: 返回数量限制

        Returns:
            过滤后的消息列表
        """
        filtered = self.history
        if topic:
            filtered = [m for m in filtered if m.topic == topic]
        if sender:
            filtered = [m for m in filtered if m.sender == sender]
        if msg_type:
            filtered = [m for m in filtered if m.type == msg_type]
        return filtered[-limit:]

    def clear_history(self) -> None:
        """清空消息历史"""
        self.history.clear()

    @property
    def subscriber_count(self) -> int:
        """获取订阅者数量"""
        return len(self._agent_handlers)
