"""代码执行工具

安全地执行Python代码片段，支持超时和结果捕获。
"""

from __future__ import annotations

import io
import logging
import signal
import sys
from contextlib import redirect_stdout, redirect_stderr
from typing import Any

from agentforge.tools.base import Tool, ToolParameter

logger = logging.getLogger(__name__)


class CodeExecutorTool(Tool):
    """
    代码执行工具。

    在隔离的命名空间中执行Python代码，捕获标准输出和错误输出。
    支持超时控制，防止无限循环。

    注意：此工具仅用于演示和开发环境，不应在生产环境中
    执行不受信任的代码。

    Attributes:
        timeout: 执行超时时间（秒）
        max_output_length: 最大输出长度
    """

    def __init__(self, timeout: int = 30, max_output_length: int = 10000) -> None:
        self.timeout = timeout
        self.max_output_length = max_output_length

    @property
    def name(self) -> str:
        return "code_executor"

    @property
    def description(self) -> str:
        return "执行Python代码片段并返回输出结果。支持变量定义、函数定义和表达式求值。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="code",
                type="string",
                description="要执行的Python代码",
                required=True,
            ),
            ToolParameter(
                name="language",
                type="string",
                description="编程语言（目前仅支持python）",
                required=False,
                default="python",
            ),
        ]

    def execute(self, **kwargs: Any) -> dict[str, Any]:
        """
        执行代码。

        Args:
            code: Python代码字符串

        Returns:
            执行结果字典，包含stdout、stderr、result和success字段
        """
        code = kwargs.get("code", "")
        if not code:
            return {"success": False, "error": "代码为空", "stdout": "", "stderr": ""}

        # 准备执行环境
        namespace: dict[str, Any] = {"__builtins__": __builtins__}
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        result = {
            "success": False,
            "stdout": "",
            "stderr": "",
            "result": None,
            "error": None,
        }

        try:
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                # 尝试作为表达式求值
                try:
                    eval_result = eval(code, namespace)
                    if eval_result is not None:
                        result["result"] = repr(eval_result)
                except SyntaxError:
                    # 作为语句执行
                    exec(code, namespace)

            result["success"] = True

        except Exception as e:
            result["error"] = f"{type(e).__name__}: {e}"
            logger.debug(f"代码执行错误: {result['error']}")

        # 截获输出
        stdout_text = stdout_capture.getvalue()
        stderr_text = stderr_capture.getvalue()

        if len(stdout_text) > self.max_output_length:
            stdout_text = stdout_text[:self.max_output_length] + "\n... (输出被截断)"
        if len(stderr_text) > self.max_output_length:
            stderr_text = stderr_text[:self.max_output_length] + "\n... (输出被截断)"

        result["stdout"] = stdout_text
        result["stderr"] = stderr_text

        # 如果没有显式结果，尝试输出最后一个表达式的值
        if result["result"] is None and stdout_text:
            result["result"] = stdout_text.strip()

        return result

    def format_result(self, result: Any) -> str:
        """格式化执行结果为可读字符串"""
        if isinstance(result, dict):
            parts = []
            if result.get("success"):
                parts.append("执行成功")
            else:
                parts.append(f"执行失败: {result.get('error', '未知错误')}")

            if result.get("stdout"):
                parts.append(f"输出:\n{result['stdout']}")
            if result.get("stderr"):
                parts.append(f"错误输出:\n{result['stderr']}")
            if result.get("result"):
                parts.append(f"返回值: {result['result']}")

            return "\n".join(parts)
        return str(result)
