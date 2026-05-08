"""短期记忆

基于滑动窗口的短期记忆实现，保留最近的N条消息。
支持token限制，自动淘汰旧消息。
"""

from __future__ import annotations

import logging
from collections import deque

from agentforge.core.message import Message
from agentforge.memory.base import Memory

logger = logging.getLogger(__name__)


class ShortTermMemory(Memory):
    """
    短期记忆：滑动窗口实现。

    使用双端队列维护最近的消息，当超过容量时自动淘汰最早的消息。
    支持按token数量限制，防止上下文窗口溢出。

    适用场景：
    - 对话历史的短期保持
    - 需要最近上下文的任务
    - Token敏感的场景

    Attributes:
        max_messages: 最大消息数量
        max_tokens: 最大token数（粗略估计）
    """

    def __init__(self, max_messages: int = 50, max_tokens: int = 8000) -> None:
        self._messages: deque[Message] = deque(maxlen=max_messages)
        self.max_messages = max_messages
        self.max_tokens = max_tokens

    def add(self, message: Message) -> None:
        """添加消息，超出容量时自动淘汰最旧的消息"""
        self._messages.append(message)
        self._enforce_token_limit()
        logger.debug(f"短期记忆添加消息，当前{len(self._messages)}条")

    def retrieve(self, query: str | None = None, limit: int = 10) -> list[Message]:
        """
        检索消息。

        短期记忆不支持语义检索，始终按时间顺序返回最近的消息。

        Args:
            query: 忽略（短期记忆不支持语义检索）
            limit: 返回数量

        Returns:
            最近的消息列表
        """
        messages = list(self._messages)
        return messages[-limit:]

    def clear(self) -> None:
        """清空记忆"""
        self._messages.clear()

    def size(self) -> int:
        """当前消息数量"""
        return len(self._messages)

    def _estimate_tokens(self, text: str) -> int:
        """粗略估计文本的token数"""
        # 简单启发式：英文约4字符/token，中文约1.5字符/token
        chinese_chars = sum(1 for c in text if '一' <= c <= '鿿')
        other_chars = len(text) - chinese_chars
        return int(chinese_chars * 1.5 + other_chars / 4)

    def _enforce_token_limit(self) -> None:
        """确保不超过token限制"""
        total_tokens = sum(
            self._estimate_tokens(str(m.content))
            for m in self._messages
        )
        while total_tokens > self.max_tokens and len(self._messages) > 1:
            removed = self._messages.popleft()
            total_tokens -= self._estimate_tokens(str(removed.content))

    def get_recent(self, n: int = 5) -> list[Message]:
        """获取最近n条消息"""
        return list(self._messages)[-n:]

    def get_by_type(self, msg_type: str, limit: int = 10) -> list[Message]:
        """按消息类型检索"""
        filtered = [m for m in self._messages if m.type.value == msg_type]
        return filtered[-limit:]
