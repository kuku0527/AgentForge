"""研究员Agent

擅长信息收集、分析和研究的Agent实现。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.tools.web_search import WebSearchTool

logger = logging.getLogger(__name__)


class ResearcherAgent(Agent):
    """
    研究员Agent。

    专注于信息收集和分析：
    - 信息搜索：从各种来源收集信息
    - 信息分析：分析和综合收集到的信息
    - 报告生成：生成结构化的研究报告
    - 知识更新：持续跟踪最新信息

    工作流程：
    1. Think: 分析研究问题，确定搜索策略
    2. Act: 执行搜索，收集信息
    3. Observe: 分析结果，提取关键信息
    """

    RESEARCHER_SYSTEM_PROMPT = """你是一个专业的研究员Agent，擅长信息收集、分析和研究。

你的研究方法：
1. 明确研究问题和范围
2. 从多个角度收集信息
3. 分析和交叉验证信息
4. 综合得出结论
5. 形成结构化报告

你擅长：
- 信息搜索和筛选
- 数据分析和解读
- 趋势识别和预测
- 报告撰写
- 批判性思维

当你认为研究任务完成时，请在报告中包含"任务完成"。"""

    def __init__(
        self,
        name: str = "researcher",
        bus: Any = None,
        verbose: bool = False,
    ) -> None:
        # 注册搜索工具
        tools = [WebSearchTool()]

        super().__init__(
            name=name,
            description="研究员Agent，擅长信息收集和分析",
            system_prompt=self.RESEARCHER_SYSTEM_PROMPT,
            bus=bus,
            tools=tools,
            verbose=verbose,
        )

        self._findings: list[str] = []
        self._sources: list[str] = []
        self._search_count = 0

    async def think(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        分析研究问题，制定搜索策略。

        Args:
            task: 研究任务描述
            context: 额外上下文

        Returns:
            研究计划
        """
        self._search_count += 1

        if self._search_count == 1:
            thought = f"研究问题: {task}\n"
            thought += "搜索策略: 从多个关键词角度搜索，收集全面信息"
        else:
            thought = f"第{self._search_count}次搜索。"
            thought += f"已收集{len(self._findings)}条发现，{len(self._sources)}个来源。"
            if self._findings:
                thought += "继续深入搜索补充信息。"
            else:
                thought += "调整搜索关键词重新搜索。"

        return thought

    async def act(self, thought: str, task: str, context: dict[str, Any] | None = None) -> Any:
        """
        执行搜索，收集信息。

        Args:
            thought: 搜索策略
            task: 原始任务
            context: 额外上下文

        Returns:
            搜索结果
        """
        # 提取搜索关键词
        keywords = self._extract_keywords(task)

        results = []
        for keyword in keywords:
            if self.tool_registry.has("web_search"):
                try:
                    search_results = self.tool_registry.execute(
                        "web_search", query=keyword, num_results=3
                    )
                    if isinstance(search_results, list):
                        results.extend(search_results)
                except Exception as e:
                    logger.warning(f"搜索 '{keyword}' 失败: {e}")

        # 记录发现
        for result in results:
            snippet = result.get("snippet", "")
            source = result.get("url", "")
            if snippet and snippet not in self._findings:
                self._findings.append(snippet)
            if source and source not in self._sources:
                self._sources.append(source)

        return {
            "results": results,
            "total_findings": len(self._findings),
            "total_sources": len(self._sources),
        }

    async def observe(self, thought: str, action_result: Any, task: str) -> str:
        """
        分析搜索结果，提取关键信息。

        Args:
            thought: 搜索策略
            action_result: 搜索结果
            task: 原始任务

        Returns:
            分析结果
        """
        if isinstance(action_result, dict):
            results = action_result.get("results", [])
            total_findings = action_result.get("total_findings", 0)

            if not results:
                return "未找到相关信息，需要调整搜索策略"

            # 分析结果
            analysis = f"本次搜索获得{len(results)}条结果。"
            analysis += f"累计发现{total_findings}条信息。"

            # 提取关键信息
            key_points = []
            for result in results:
                snippet = result.get("snippet", "")
                if snippet:
                    key_points.append(snippet[:100])

            if key_points:
                analysis += "\n关键发现:\n"
                for point in key_points[:3]:
                    analysis += f"- {point}\n"

            # 判断是否收集到足够信息
            if total_findings >= 5:
                analysis += "\n已收集足够信息，可以生成研究报告。任务完成"
            else:
                analysis += "\n信息尚不充分，需要继续搜索。"

            return analysis

        return f"研究操作完成: {str(action_result)[:200]}"

    def _extract_keywords(self, task: str) -> list[str]:
        """从任务描述中提取搜索关键词"""
        keywords = []

        # 移除常见停用词和标点
        task_clean = task.replace("，", " ").replace("。", " ").replace("、", " ")
        task_clean = task_clean.replace(",", " ").replace(".", " ")

        # 提取关键短语
        words = task_clean.split()
        # 过滤短词
        keywords = [w for w in words if len(w) > 1][:5]

        # 如果关键词太少，使用整个任务作为关键词
        if len(keywords) < 2:
            keywords = [task[:50]]

        return keywords

    def get_report(self) -> str:
        """生成研究报告"""
        if not self._findings:
            return "未收集到足够信息，无法生成报告"

        report = "=== 研究报告 ===\n\n"
        report += "一、研究发现\n"
        for i, finding in enumerate(self._findings, 1):
            report += f"{i}. {finding}\n"

        report += f"\n二、信息来源\n"
        for i, source in enumerate(self._sources[:5], 1):
            report += f"{i}. {source}\n"

        report += f"\n三、总结\n"
        report += f"共收集{len(self._findings)}条发现，来自{len(self._sources)}个来源。\n"

        return report
