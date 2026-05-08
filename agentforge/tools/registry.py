"""工具注册表

管理工具的注册、发现和调用。
支持装饰器方式注册工具函数。
"""

from __future__ import annotations

import inspect
import logging
from typing import Any, Callable

from agentforge.tools.base import Tool, ToolParameter, ToolSchema

logger = logging.getLogger(__name__)


class FunctionTool(Tool):
    """将普通函数包装为Tool"""

    def __init__(
        self,
        func: Callable[..., Any],
        tool_name: str,
        tool_description: str,
    ) -> None:
        self._func = func
        self._name = tool_name
        self._description = tool_description
        self._parameters = self._extract_parameters(func)

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def parameters(self) -> list[ToolParameter]:
        return self._parameters

    def execute(self, **kwargs: Any) -> Any:
        return self._func(**kwargs)

    def _extract_parameters(self, func: Callable[..., Any]) -> list[ToolParameter]:
        """从函数签名自动提取参数定义"""
        sig = inspect.signature(func)
        params = []
        hints = func.__annotations__ if hasattr(func, "__annotations__") else {}

        for name, param in sig.parameters.items():
            if name == "self":
                continue

            # 确定参数类型
            param_type = "string"
            if name in hints:
                hint = hints[name]
                type_map = {
                    str: "string",
                    int: "integer",
                    float: "number",
                    bool: "boolean",
                    list: "array",
                    dict: "object",
                }
                param_type = type_map.get(hint, "string")

            # 确定是否必需
            required = param.default == inspect.Parameter.empty
            default = None if required else param.default

            # 从docstring提取描述
            description = self._extract_param_doc(func, name)

            params.append(ToolParameter(
                name=name,
                type=param_type,
                description=description,
                required=required,
                default=default,
            ))

        return params

    def _extract_param_doc(self, func: Callable[..., Any], param_name: str) -> str:
        """从docstring提取参数描述"""
        doc = func.__doc__ or ""
        # 简单解析Args: 部分
        in_args = False
        for line in doc.split("\n"):
            line = line.strip()
            if line.startswith("Args:") or line.startswith("参数:"):
                in_args = True
                continue
            if in_args:
                if line.startswith("Returns:") or line.startswith("返回") or line == "":
                    break
                if param_name in line:
                    # 提取描述
                    parts = line.split(":", 1)
                    if len(parts) > 1:
                        return parts[1].strip()
        return ""


class ToolRegistry:
    """
    工具注册表。

    管理所有可用工具，支持按名称查找和调用。

    Attributes:
        _tools: 工具名称到工具实例的映射
    """

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """
        注册工具。

        Args:
            tool: 工具实例
        """
        self._tools[tool.name] = tool
        logger.info(f"注册工具: {tool.name}")

    def register_function(
        self,
        func: Callable[..., Any],
        name: str | None = None,
        description: str | None = None,
    ) -> None:
        """
        注册函数为工具。

        Args:
            func: 工具函数
            name: 工具名称，默认使用函数名
            description: 工具描述，默认使用函数docstring
        """
        tool_name = name or func.__name__
        tool_desc = description or func.__doc__ or f"工具: {tool_name}"
        tool = FunctionTool(func, tool_name, tool_desc)
        self.register(tool)

    def get(self, name: str) -> Tool | None:
        """按名称获取工具"""
        return self._tools.get(name)

    def execute(self, name: str, **kwargs: Any) -> Any:
        """
        执行指定工具。

        Args:
            name: 工具名称
            **kwargs: 工具参数

        Returns:
            工具执行结果

        Raises:
            ValueError: 工具不存在
        """
        tool = self._tools.get(name)
        if not tool:
            raise ValueError(f"工具 '{name}' 未注册。可用工具: {list(self._tools.keys())}")

        validated_args = tool.validate_args(**kwargs)
        result = tool.execute(**validated_args)
        return result

    def list_tools(self) -> list[ToolSchema]:
        """获取所有工具的Schema列表"""
        return [tool.get_schema() for tool in self._tools.values()]

    def get_tool_names(self) -> list[str]:
        """获取所有工具名称"""
        return list(self._tools.keys())

    def has(self, name: str) -> bool:
        """检查工具是否存在"""
        return name in self._tools

    def unregister(self, name: str) -> None:
        """注销工具"""
        self._tools.pop(name, None)

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools


def tool(name: str | None = None, description: str | None = None) -> Callable[..., Any]:
    """
    装饰器：将函数注册为工具。

    使用方式:
        @tool(name="my_tool", description="我的工具")
        def my_tool_func(param1: str, param2: int = 10) -> str:
            ...

    Args:
        name: 工具名称，默认使用函数名
        description: 工具描述，默认使用函数docstring

    Returns:
        装饰器函数
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        # 将工具信息附加到函数上，供后续注册使用
        func._tool_name = name or func.__name__
        func._tool_description = description or func.__doc__ or f"工具: {func._tool_name}"
        func._is_tool = True
        return func
    return decorator


def auto_register_tools(registry: ToolRegistry, module: Any) -> None:
    """
    自动注册模块中所有用@tool装饰器标记的函数。

    Args:
        registry: 工具注册表
        module: 要扫描的模块
    """
    for attr_name in dir(module):
        attr = getattr(module, attr_name)
        if callable(attr) and getattr(attr, "_is_tool", False):
            registry.register_function(
                attr,
                name=attr._tool_name,
                description=attr._tool_description,
            )
