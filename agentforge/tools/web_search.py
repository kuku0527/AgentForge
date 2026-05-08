"""网络搜索工具

模拟网络搜索功能，用于Agent的信息收集。
在实际部署时可以替换为真实的搜索引擎API。
"""

from __future__ import annotations

import logging
import re
from typing import Any

from agentforge.tools.base import Tool, ToolParameter

logger = logging.getLogger(__name__)


class WebSearchTool(Tool):
    """
    网络搜索工具。

    提供模拟的网络搜索功能。在演示环境中返回预设的搜索结果，
    在生产环境中可替换为Google/Bing等搜索引擎API。

    Attributes:
        max_results: 最大返回结果数
    """

    # 模拟搜索结果数据库
    _knowledge_base: dict[str, list[dict[str, str]]] = {
        "python": [
            {"title": "Python官方文档", "url": "https://docs.python.org", "snippet": "Python是一种解释型、面向对象的高级编程语言。"},
            {"title": "Python教程 - 廖雪峰", "url": "https://liaoxuefeng.com", "snippet": "从零开始学习Python编程语言。"},
        ],
        "机器学习": [
            {"title": "机器学习入门", "url": "https://ml入门.com", "snippet": "机器学习是人工智能的一个分支，通过数据驱动的方式让计算机学习。"},
            {"title": "Scikit-learn文档", "url": "https://scikit-learn.org", "snippet": "Python机器学习库，提供各种分类、回归、聚类算法。"},
        ],
        "agent": [
            {"title": "AI Agent概述", "url": "https://agent概述.com", "snippet": "AI Agent是能够自主执行任务的人工智能系统，具备感知、推理和行动能力。"},
            {"title": "多智能体系统", "url": "https://multi-agent.com", "snippet": "多智能体系统是由多个自主Agent组成的协作系统。"},
        ],
        "reAct": [
            {"title": "ReAct框架", "url": "https://react框架.com", "snippet": "ReAct是一种将推理和行动结合的AI Agent框架，交替进行思考和执行。"},
        ],
    }

    def __init__(self, max_results: int = 5) -> None:
        self.max_results = max_results

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "搜索互联网获取信息。输入搜索关键词，返回相关的网页标题、URL和摘要。"

    @property
    def parameters(self) -> list[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="搜索关键词",
                required=True,
            ),
            ToolParameter(
                name="num_results",
                type="integer",
                description="返回结果数量",
                required=False,
                default=5,
            ),
        ]

    def execute(self, **kwargs: Any) -> list[dict[str, str]]:
        """
        执行搜索。

        Args:
            query: 搜索关键词
            num_results: 返回结果数量

        Returns:
            搜索结果列表，每个结果包含title、url和snippet
        """
        query = kwargs.get("query", "").lower()
        num_results = kwargs.get("num_results", self.max_results)

        if not query:
            return [{"title": "错误", "url": "", "snippet": "搜索关键词不能为空"}]

        # 在知识库中搜索
        results = []
        for key, entries in self._knowledge_base.items():
            if key in query or query in key:
                results.extend(entries)

        # 如果没有匹配，返回通用结果
        if not results:
            results = [
                {
                    "title": f"搜索结果: {query}",
                    "url": f"https://search.example.com?q={query}",
                    "snippet": f"关于'{query}'的搜索结果。这是一个模拟搜索，实际部署时请配置真实的搜索引擎API。",
                },
            ]

        logger.info(f"搜索 '{query}': 返回 {len(results[:num_results])} 条结果")
        return results[:num_results]

    def format_result(self, result: Any) -> str:
        """格式化搜索结果"""
        if not isinstance(result, list):
            return str(result)

        parts = []
        for i, item in enumerate(result, 1):
            parts.append(f"{i}. {item.get('title', '无标题')}")
            parts.append(f"   URL: {item.get('url', '')}")
            parts.append(f"   摘要: {item.get('snippet', '')}")
            parts.append("")

        return "\n".join(parts)
