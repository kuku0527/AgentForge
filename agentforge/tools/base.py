"""工具基类

定义工具系统的抽象基类和参数schema。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class ToolParameter(BaseModel):
    """工具参数定义"""
    name: str
    type: str = "string"
    description: str = ""
    required: bool = True
    default: Any = None
    enum: list[Any] | None = None


class ToolSchema(BaseModel):
    """工具的JSON Schema描述"""
    name: str
    description: str
    parameters: list[ToolParameter] = []
    returns: str = "Any"

    def to_openai_function(self) -> dict[str, Any]:
        """转换为OpenAI函数调用格式"""
        properties = {}
        required = []
        for param in self.parameters:
            prop: dict[str, Any] = {
                "type": param.type,
                "description": param.description,
            }
            if param.enum:
                prop["enum"] = param.enum
            properties[param.name] = prop
            if param.required:
                required.append(param.name)

        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        }


class Tool(ABC):
    """
    工具抽象基类。

    工具是Agent执行具体操作的能力单元。
    每个工具定义了名称、描述、参数和执行逻辑。

    子类需要实现：
    - name属性：工具名称
    - description属性：工具描述
    - parameters属性：参数定义列表
    - execute方法：执行逻辑
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述"""
        ...

    @property
    def parameters(self) -> list[ToolParameter]:
        """参数定义列表，默认无参数"""
        return []

    @abstractmethod
    def execute(self, **kwargs: Any) -> Any:
        """
        执行工具。

        Args:
            **kwargs: 工具参数

        Returns:
            执行结果
        """
        ...

    def get_schema(self) -> ToolSchema:
        """获取工具的Schema描述"""
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )

    def validate_args(self, **kwargs: Any) -> dict[str, Any]:
        """验证参数"""
        validated = {}
        for param in self.parameters:
            if param.name in kwargs:
                validated[param.name] = kwargs[param.name]
            elif param.required:
                raise ValueError(f"缺少必需参数: {param.name}")
            elif param.default is not None:
                validated[param.name] = param.default
        return validated

    def format_result(self, result: Any) -> str:
        """格式化执行结果"""
        if isinstance(result, str):
            return result
        return str(result)

    def __repr__(self) -> str:
        return f"Tool(name='{self.name}')"
