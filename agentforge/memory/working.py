"""工作记忆

临时的Scratchpad记忆，用于推理过程中的中间状态暂存。
类似于人类的"工作台"，存放当前正在处理的信息。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.core.message import Message
from agentforge.memory.base import Memory

logger = logging.getLogger(__name__)


class WorkingMemory(Memory):
    """
    工作记忆：临时Scratchpad。

    以键值对形式存储推理过程中的中间结果。
    不需要持久化，仅在当前任务执行期间有效。

    适用场景：
    - 推理过程中的中间状态暂存
    - 存储当前步骤的计划和子目标
    - 暂存工具调用的结果

    Attributes:
        _data: 键值对存储
        _notes: 自由文本笔记列表
    """

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._notes: list[str] = []
        self._scratchpad: list[Message] = []

    def set(self, key: str, value: Any) -> None:
        """
        设置工作记忆中的键值对。

        Args:
            key: 键名
            value: 值（任意类型）
        """
        self._data[key] = value
        logger.debug(f"工作记忆设置: {key} = {str(value)[:100]}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取工作记忆中的值。

        Args:
            key: 键名
            default: 默认值

        Returns:
            存储的值
        """
        return self._data.get(key, default)

    def has(self, key: str) -> bool:
        """检查键是否存在"""
        return key in self._data

    def delete(self, key: str) -> None:
        """删除指定键"""
        self._data.pop(key, None)

    def add_note(self, note: str) -> None:
        """
        添加一条笔记。

        笔记是自由格式的文本，用于记录推理过程中的重要信息。

        Args:
            note: 笔记内容
        """
        self._notes.append(note)
        logger.debug(f"工作记忆笔记: {note[:100]}")

    def get_notes(self) -> list[str]:
        """获取所有笔记"""
        return self._notes.copy()

    def add(self, message: Message) -> None:
        """添加消息到scratchpad"""
        self._scratchpad.append(message)

    def retrieve(self, query: str | None = None, limit: int = 10) -> list[Message]:
        """检索scratchpad中的消息"""
        return self._scratchpad[-limit:]

    def clear(self) -> None:
        """清空工作记忆"""
        self._data.clear()
        self._notes.clear()
        self._scratchpad.clear()

    def size(self) -> int:
        """获取数据条目数"""
        return len(self._data)

    def get_all(self) -> dict[str, Any]:
        """获取所有键值对"""
        return self._data.copy()

    def to_context_string(self) -> str:
        """
        将工作记忆格式化为上下文字符串，适合注入到提示词中。

        Returns:
            格式化的上下文字符串
        """
        parts = []

        if self._data:
            parts.append("=== 工作记忆 ===")
            for key, value in self._data.items():
                parts.append(f"[{key}]: {value}")

        if self._notes:
            parts.append("\n=== 推理笔记 ===")
            for i, note in enumerate(self._notes, 1):
                parts.append(f"{i}. {note}")

        return "\n".join(parts) if parts else "(工作记忆为空)"

    def set_plan(self, plan: list[str]) -> None:
        """设置当前执行计划"""
        self.set("plan", plan)
        self.set("current_step", 0)

    def get_plan(self) -> list[str]:
        """获取当前计划"""
        return self.get("plan", [])

    def advance_step(self) -> str | None:
        """推进到计划的下一步"""
        plan = self.get_plan()
        current = self.get("current_step", 0)
        if current < len(plan):
            step = plan[current]
            self.set("current_step", current + 1)
            return step
        return None

    def get_current_step(self) -> int:
        """获取当前步骤索引"""
        return self.get("current_step", 0)

    def set_subgoal(self, subgoal: str) -> None:
        """设置当前子目标"""
        self.set("current_subgoal", subgoal)

    def get_subgoal(self) -> str:
        """获取当前子目标"""
        return self.get("current_subgoal", "")
