"""代码审查Agent

擅长代码审查、质量分析和改进建议的Agent。
"""

from __future__ import annotations

import logging
import re
from typing import Any

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType

logger = logging.getLogger(__name__)


class ReviewerAgent(Agent):
    """
    代码审查Agent。

    专注于代码审查和质量分析：
    - 代码风格检查
    - 潜在bug识别
    - 性能问题分析
    - 安全漏洞检测
    - 改进建议

    审查维度：
    1. 正确性：代码是否正确实现了需求
    2. 可读性：代码是否易于理解
    3. 可维护性：代码是否易于修改和扩展
    4. 性能：是否有性能瓶颈
    5. 安全性：是否存在安全隐患
    """

    REVIEWER_SYSTEM_PROMPT = """你是一个专业的代码审查Agent，擅长发现代码中的问题并提供改进建议。

你的审查标准：
1. 正确性 - 代码逻辑是否正确，边界条件是否处理
2. 可读性 - 命名是否清晰，结构是否合理
3. 可维护性 - 是否遵循DRY原则，模块化程度
4. 性能 - 是否有明显的性能问题
5. 安全性 - 是否有潜在的安全风险

审查时请：
- 指出具体问题并说明原因
- 提供改进建议和示例代码
- 给出整体质量评分（1-10分）

当你认为审查完成时，请在结论中包含"任务完成"。"""

    def __init__(
        self,
        name: str = "reviewer",
        bus: Any = None,
        verbose: bool = False,
    ) -> None:
        super().__init__(
            name=name,
            description="代码审查Agent，擅长代码质量分析和改进建议",
            system_prompt=self.REVIEWER_SYSTEM_PROMPT,
            bus=bus,
            verbose=verbose,
        )

        self._issues: list[dict[str, str]] = []
        self._review_complete = False

    async def think(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        分析代码，识别审查重点。

        Args:
            task: 代码或代码审查任务描述
            context: 额外上下文

        Returns:
            审查计划
        """
        # 提取代码
        code = self._extract_code(task)
        if not code:
            return f"分析任务: {task}\n计划: 对提供的代码进行全面审查"

        # 分析代码特征
        lines = code.split("\n")
        has_functions = any("def " in line for line in lines)
        has_classes = any("class " in line for line in lines)
        has_error_handling = any("try:" in line or "except" in line for line in lines)

        thought = f"代码分析: {len(lines)}行"
        if has_functions:
            thought += "，包含函数定义"
        if has_classes:
            thought += "，包含类定义"
        if not has_error_handling:
            thought += "，注意缺少错误处理"

        thought += "\n审查计划: 从正确性、可读性、可维护性、性能、安全性五个维度进行审查"
        return thought

    async def act(self, thought: str, task: str, context: dict[str, Any] | None = None) -> Any:
        """
        执行代码审查。

        Args:
            thought: 审查计划
            task: 原始任务
            context: 额外上下文

        Returns:
            审查结果
        """
        code = self._extract_code(task)
        if not code:
            return {"error": "未找到需要审查的代码"}

        issues = []
        score = 10  # 满分10分

        # 1. 正确性检查
        correctness_issues = self._check_correctness(code)
        issues.extend(correctness_issues)
        score -= len(correctness_issues) * 1.5

        # 2. 可读性检查
        readability_issues = self._check_readability(code)
        issues.extend(readability_issues)
        score -= len(readability_issues) * 1.0

        # 3. 可维护性检查
        maintainability_issues = self._check_maintainability(code)
        issues.extend(maintainability_issues)
        score -= len(maintainability_issues) * 1.2

        # 4. 性能检查
        performance_issues = self._check_performance(code)
        issues.extend(performance_issues)
        score -= len(performance_issues) * 0.8

        # 5. 安全性检查
        security_issues = self._check_security(code)
        issues.extend(security_issues)
        score -= len(security_issues) * 2.0

        score = max(0, min(10, score))

        self._issues = issues
        return {
            "issues": issues,
            "score": round(score, 1),
            "summary": self._generate_summary(issues, score),
        }

    async def observe(self, thought: str, action_result: Any, task: str) -> str:
        """
        总结审查结果。

        Args:
            thought: 审查计划
            action_result: 审查结果
            task: 原始任务

        Returns:
            审查结论
        """
        if isinstance(action_result, dict):
            if "error" in action_result:
                return f"审查失败: {action_result['error']}"

            issues = action_result.get("issues", [])
            score = action_result.get("score", 0)
            summary = action_result.get("summary", "")

            result = f"代码审查完成。质量评分: {score}/10\n"
            result += f"发现 {len(issues)} 个问题\n"
            if summary:
                result += f"总结: {summary}\n"

            if issues:
                result += "主要问题:\n"
                for issue in issues[:5]:
                    result += f"- [{issue.get('severity', 'info')}] {issue.get('message', '')}\n"

            result += "任务完成"
            return result

        return f"审查操作完成: {str(action_result)[:200]}"

    def _extract_code(self, text: str) -> str:
        """从文本中提取代码块"""
        # 尝试提取```python ... ```代码块
        match = re.search(r'```(?:python)?\s*\n(.*?)\n```', text, re.DOTALL)
        if match:
            return match.group(1)

        # 如果文本本身看起来像代码
        if any(keyword in text for keyword in ["def ", "class ", "import ", "print("]):
            return text

        return ""

    def _check_correctness(self, code: str) -> list[dict[str, str]]:
        """检查代码正确性"""
        issues = []

        # 检查基本语法（简单检查）
        lines = code.split("\n")
        indent_errors = 0
        for i, line in enumerate(lines, 1):
            stripped = line.rstrip()
            if stripped and not stripped.startswith("#"):
                # 检查括号匹配
                if stripped.count("(") != stripped.count(")"):
                    issues.append({
                        "severity": "warning",
                        "type": "correctness",
                        "line": str(i),
                        "message": f"第{i}行: 括号不匹配",
                    })

        # 检查除零风险
        if "/ 0" in code or "/0" in code:
            issues.append({
                "severity": "error",
                "type": "correctness",
                "message": "存在除零风险",
            })

        return issues

    def _check_readability(self, code: str) -> list[dict[str, str]]:
        """检查代码可读性"""
        issues = []
        lines = code.split("\n")

        # 检查行长度
        for i, line in enumerate(lines, 1):
            if len(line) > 120:
                issues.append({
                    "severity": "info",
                    "type": "readability",
                    "message": f"第{i}行: 行长度超过120字符 ({len(line)}字符)",
                })

        # 检查命名规范
        # 简单检查：变量名是否过短
        single_char_vars = re.findall(r'\b[a-z]\b\s*=', code)
        if len(single_char_vars) > 3:
            issues.append({
                "severity": "info",
                "type": "readability",
                "message": f"存在{len(single_char_vars)}个单字符变量名，建议使用更有意义的名称",
            })

        return issues

    def _check_maintainability(self, code: str) -> list[dict[str, str]]:
        """检查可维护性"""
        issues = []

        # 检查是否有文档字符串
        if "def " in code and '"""' not in code and "'''" not in code:
            issues.append({
                "severity": "warning",
                "type": "maintainability",
                "message": "函数缺少文档字符串",
            })

        # 检查代码重复（简单检查）
        lines = [l.strip() for l in code.split("\n") if l.strip() and not l.strip().startswith("#")]
        if len(lines) > 10:
            unique_lines = set(lines)
            if len(unique_lines) < len(lines) * 0.7:
                issues.append({
                    "severity": "warning",
                    "type": "maintainability",
                    "message": "代码存在较多重复，建议提取公共逻辑",
                })

        return issues

    def _check_performance(self, code: str) -> list[dict[str, str]]:
        """检查性能问题"""
        issues = []

        # 检查嵌套循环
        nested_loop_pattern = r'for\s+\w+\s+in\s+.*:\s*\n\s+.*for\s+\w+\s+in\s+'
        if re.search(nested_loop_pattern, code):
            issues.append({
                "severity": "warning",
                "type": "performance",
                "message": "存在嵌套循环，可能导致O(n^2)时间复杂度",
            })

        # 检查字符串拼接
        if '+= "' in code or "+= '" in code:
            issues.append({
                "severity": "info",
                "type": "performance",
                "message": "字符串拼接操作，大量数据时建议使用join()",
            })

        return issues

    def _check_security(self, code: str) -> list[dict[str, str]]:
        """检查安全性"""
        issues = []

        # 检查eval/exec
        if "eval(" in code and "safe" not in code.lower():
            issues.append({
                "severity": "error",
                "type": "security",
                "message": "使用了eval()函数，存在代码注入风险",
            })

        if "exec(" in code:
            issues.append({
                "severity": "error",
                "type": "security",
                "message": "使用了exec()函数，存在代码注入风险",
            })

        # 检查硬编码敏感信息
        patterns = [
            (r'password\s*=\s*["\']', "可能存在硬编码密码"),
            (r'api_key\s*=\s*["\']', "可能存在硬编码API密钥"),
            (r'secret\s*=\s*["\']', "可能存在硬编码密钥"),
        ]
        for pattern, msg in patterns:
            if re.search(pattern, code, re.IGNORECASE):
                issues.append({
                    "severity": "error",
                    "type": "security",
                    "message": msg,
                })

        return issues

    def _generate_summary(self, issues: list[dict[str, str]], score: float) -> str:
        """生成审查总结"""
        if not issues:
            return "代码质量优秀，未发现明显问题"

        severity_count = {}
        for issue in issues:
            sev = issue.get("severity", "info")
            severity_count[sev] = severity_count.get(sev, 0) + 1

        summary_parts = []
        if "error" in severity_count:
            summary_parts.append(f"{severity_count['error']}个严重问题")
        if "warning" in severity_count:
            summary_parts.append(f"{severity_count['warning']}个警告")
        if "info" in severity_count:
            summary_parts.append(f"{severity_count['info']}个建议")

        if score >= 8:
            quality = "良好"
        elif score >= 6:
            quality = "一般"
        elif score >= 4:
            quality = "较差"
        else:
            quality = "很差"

        return f"代码质量{quality}，共发现{', '.join(summary_parts)}"
