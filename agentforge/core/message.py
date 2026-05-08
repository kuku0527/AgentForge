"""消息类型定义

定义Agent间通信的消息格式，支持多种消息类型和元数据。
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MessageType(str, Enum):
    """消息类型枚举"""
    TEXT = "text"                    # 普通文本消息
    TASK = "task"                   # 任务分配
    RESULT = "result"               # 任务结果
    QUERY = "query"                 # 查询请求
    RESPONSE = "response"           # 查询响应
    BROADCAST = "broadcast"         # 广播消息
    SYSTEM = "system"               # 系统指令
    TOOL_CALL = "tool_call"         # 工具调用
    TOOL_RESULT = "tool_result"     # 工具结果
    ERROR = "error"                 # 错误消息
    FEEDBACK = "feedback"           # 反馈消息
    PLAN = "plan"                   # 计划消息
    VOTE = "vote"                   # 投票消息
    DEBATE = "debate"               # 辩论消息


class Message(BaseModel):
    """
    Agent间通信的消息载体。

    支持发布-订阅模式，通过topic进行消息路由。
    每条消息都有唯一ID和时间戳，支持消息链追踪。

    Attributes:
        id: 消息唯一标识符
        type: 消息类型
        sender: 发送者Agent名称
        receiver: 接收者Agent名称，None表示广播
        topic: 消息主题，用于发布-订阅路由
        content: 消息内容
        metadata: 附加元数据
        timestamp: 消息创建时间
        parent_id: 父消息ID，用于追踪对话链
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    type: MessageType = MessageType.TEXT
    sender: str = ""
    receiver: str | None = None
    topic: str = "default"
    content: Any = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.now)
    parent_id: str | None = None

    def reply(self, content: Any, msg_type: MessageType = MessageType.RESPONSE, **kwargs: Any) -> Message:
        """创建回复消息，自动设置发送者、接收者和parent_id"""
        return Message(
            type=msg_type,
            sender=self.receiver or "",
            receiver=self.sender,
            topic=self.topic,
            content=content,
            parent_id=self.id,
            **kwargs,
        )

    def __str__(self) -> str:
        return f"[{self.type.value}] {self.sender} -> {self.receiver or 'ALL'}: {str(self.content)[:80]}"
