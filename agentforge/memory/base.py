"""记忆系统接口

定义记忆系统的抽象基类，所有记忆实现都需要遵循此接口。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from agentforge.core.message import Message


class Memory(ABC):
    """
    记忆系统抽象基类。

    记忆系统负责存储和检索Agent的对话历史和推理过程。
    不同的记忆实现有不同的存储策略：
    - ShortTermMemory: 滑动窗口，保留最近的消息
    - LongTermMemory: 基于向量相似度的长期记忆
    - WorkingMemory: 临时工作记忆，用于推理过程中的暂存
    """

    @abstractmethod
    def add(self, message: Message) -> None:
        """
        添加一条消息到记忆。

        Args:
            message: 要添加的消息
        """
        ...

    @abstractmethod
    def retrieve(self, query: str | None = None, limit: int = 10) -> list[Message]:
        """
        检索记忆中的消息。

        Args:
            query: 检索查询，None表示按时间顺序返回
            limit: 返回数量限制

        Returns:
            消息列表
        """
        ...

    @abstractmethod
    def clear(self) -> None:
        """清空记忆"""
        ...

    @abstractmethod
    def size(self) -> int:
        """获取记忆中的消息数量"""
        ...

    def get_context_window(self, max_tokens: int = 4000) -> list[Message]:
        """
        获取适合放入上下文窗口的消息列表。

        默认实现按时间倒序返回，直到达到token限制。
        子类可以覆盖此方法提供更智能的选择策略。

        Args:
            max_tokens: 最大token数

        Returns:
            消息列表（按时间正序）
        """
        messages = self.retrieve(limit=100)
        result = []
        total_chars = 0
        # 粗略估计：1个中文字符约2个token
        for msg in reversed(messages):
            content_len = len(str(msg.content))
            if total_chars + content_len > max_tokens * 0.5:
                break
            result.append(msg)
            total_chars += content_len
        result.reverse()
        return result
