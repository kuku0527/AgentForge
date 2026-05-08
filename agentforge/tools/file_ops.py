"""文件操作工具

安全的文件读写操作，支持路径限制和大小控制。
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from agentforge.tools.base import Tool, ToolParameter

logger = logging.getLogger(__name__)


class FileOpsTool(Tool):
    """
    文件操作工具。

    提供安全的文件读写功能，支持路径白名单限制和文件大小控制。

    Attributes:
        base_path: 基础路径，所有操作限制在此路径下
        max_file_size: 最大文件大小（字节）
    """

    def __init__(self, base_path: str = ".", max_file_size: int = 1024 * 1024) -> None:
        self.base_path = Path(base_path).resolve()
        self.max_file_size = max_file_size

    @property
    def name(self) -> str:
        return "file_ops"

    @property
    def description(self) -> str:
        return "文件操作工具。支持读取、写入和列出文件。所有操作限制在指定的基础路径下。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="operation",
                type="string",
                description="操作类型: read(读取), write(写入), list(列出目录), exists(检查存在)",
                required=True,
            ),
            ToolParameter(
                name="path",
                type="string",
                description="文件路径（相对于基础路径）",
                required=True,
            ),
            ToolParameter(
                name="content",
                type="string",
                description="写入内容（仅write操作需要）",
                required=False,
                default="",
            ),
        ]

    def execute(self, **kwargs: Any) -> Any:
        """
        执行文件操作。

        Args:
            operation: 操作类型
            path: 文件路径
            content: 写入内容

        Returns:
            操作结果
        """
        operation = kwargs.get("operation", "")
        rel_path = kwargs.get("path", "")
        content = kwargs.get("content", "")

        # 解析安全路径
        try:
            full_path = self._safe_path(rel_path)
        except ValueError as e:
            return {"success": False, "error": str(e)}

        if operation == "read":
            return self._read_file(full_path)
        elif operation == "write":
            return self._write_file(full_path, content)
        elif operation == "list":
            return self._list_directory(full_path)
        elif operation == "exists":
            return {"success": True, "exists": full_path.exists()}
        else:
            return {"success": False, "error": f"不支持的操作: {operation}"}

    def _safe_path(self, rel_path: str) -> Path:
        """
        解析安全路径，确保不超出基础路径。

        Args:
            rel_path: 相对路径

        Returns:
            解析后的绝对路径

        Raises:
            ValueError: 路径不安全
        """
        if not rel_path:
            return self.base_path

        full_path = (self.base_path / rel_path).resolve()

        # 安全检查：确保路径在基础路径下
        if not str(full_path).startswith(str(self.base_path)):
            raise ValueError(f"路径越界: {rel_path} (不允许访问基础路径之外的文件)")

        return full_path

    def _read_file(self, path: Path) -> dict[str, Any]:
        """读取文件"""
        if not path.exists():
            return {"success": False, "error": f"文件不存在: {path.name}"}

        if not path.is_file():
            return {"success": False, "error": f"不是文件: {path.name}"}

        try:
            content = path.read_text(encoding="utf-8")
            if len(content) > self.max_file_size:
                content = content[:self.max_file_size] + "\n... (文件过大，已截断)"
            return {
                "success": True,
                "content": content,
                "size": path.stat().st_size,
                "path": str(path.relative_to(self.base_path)),
            }
        except Exception as e:
            return {"success": False, "error": f"读取失败: {e}"}

    def _write_file(self, path: Path, content: str) -> dict[str, Any]:
        """写入文件"""
        try:
            # 确保目录存在
            path.parent.mkdir(parents=True, exist_ok=True)

            if len(content.encode("utf-8")) > self.max_file_size:
                return {"success": False, "error": f"内容过大，超过 {self.max_file_size} 字节限制"}

            path.write_text(content, encoding="utf-8")
            return {
                "success": True,
                "path": str(path.relative_to(self.base_path)),
                "size": len(content.encode("utf-8")),
            }
        except Exception as e:
            return {"success": False, "error": f"写入失败: {e}"}

    def _list_directory(self, path: Path) -> dict[str, Any]:
        """列出目录内容"""
        if not path.exists():
            return {"success": False, "error": f"目录不存在: {path.name}"}

        if not path.is_dir():
            return {"success": False, "error": f"不是目录: {path.name}"}

        try:
            entries = []
            for item in sorted(path.iterdir()):
                entry = {
                    "name": item.name,
                    "type": "dir" if item.is_dir() else "file",
                }
                if item.is_file():
                    entry["size"] = item.stat().st_size
                entries.append(entry)

            return {
                "success": True,
                "entries": entries,
                "path": str(path.relative_to(self.base_path)),
            }
        except Exception as e:
            return {"success": False, "error": f"列出目录失败: {e}"}

    def format_result(self, result: Any) -> str:
        """格式化操作结果"""
        if not isinstance(result, dict):
            return str(result)

        if not result.get("success"):
            return f"操作失败: {result.get('error', '未知错误')}"

        if "content" in result:
            return result["content"]
        elif "entries" in result:
            entries = result["entries"]
            lines = [f"目录 {result.get('path', '.')}: "]
            for entry in entries:
                prefix = "[DIR] " if entry["type"] == "dir" else "[FILE]"
                size_info = f" ({entry.get('size', 0)} bytes)" if entry["type"] == "file" else ""
                lines.append(f"  {prefix} {entry['name']}{size_info}")
            return "\n".join(lines)
        elif "exists" in result:
            return f"文件{'存在' if result['exists'] else '不存在'}"

        return str(result)
