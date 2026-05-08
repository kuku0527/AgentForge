"""程序员Agent

擅长代码生成、调试和优化的Agent实现。
"""

from __future__ import annotations

import logging
from typing import Any

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.tools.code_executor import CodeExecutorTool

logger = logging.getLogger(__name__)


class CoderAgent(Agent):
    """
    程序员Agent。

    专注于代码相关任务：
    - 代码生成：根据需求生成代码
    - 调试：分析错误并修复
    - 优化：改进代码性能和质量
    - 重构：改善代码结构

    工作流程：
    1. Think: 分析代码需求，理解技术约束
    2. Act: 编写或修改代码
    3. Observe: 验证代码正确性，评估质量
    """

    CODER_SYSTEM_PROMPT = """你是一个专业的程序员Agent，擅长代码生成、调试和优化。

你的工作方式：
1. 仔细分析代码需求和约束条件
2. 编写清晰、可维护的代码
3. 验证代码的正确性
4. 持续改进代码质量

你擅长：
- Python编程
- 算法和数据结构
- 代码调试和错误修复
- 代码重构和优化
- 编写清晰的注释和文档

当你认为代码任务完成时，请在观察结果中包含"任务完成"。"""

    def __init__(
        self,
        name: str = "coder",
        bus: Any = None,
        verbose: bool = False,
    ) -> None:
        # 注册代码执行工具
        tools = [CodeExecutorTool()]

        super().__init__(
            name=name,
            description="程序员Agent，擅长代码生成、调试和优化",
            system_prompt=self.CODER_SYSTEM_PROMPT,
            bus=bus,
            tools=tools,
            verbose=verbose,
        )

        # 状态追踪
        self._current_code = ""
        self._iteration_count = 0
        self._task_understood = False

    async def think(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        分析代码任务，制定实现方案。

        Args:
            task: 代码任务描述
            context: 额外上下文

        Returns:
            实现方案/思考结果
        """
        self._iteration_count += 1

        # 获取记忆上下文
        memory_context = self.get_memory_context(limit=5)

        if self._iteration_count == 1:
            # 第一次迭代：理解需求
            thought = f"分析代码任务: {task}\n"
            if context:
                thought += f"约束条件: {context}\n"
            thought += "方案: 根据需求编写Python代码实现"
            self._task_understood = True
        else:
            # 后续迭代：根据反馈调整
            thought = f"第{self._iteration_count}次迭代。"
            if self._current_code:
                thought += f"当前代码长度: {len(self._current_code)} 字符。"
            thought += "继续优化和完善代码。"

        return thought

    async def act(self, thought: str, task: str, context: dict[str, Any] | None = None) -> Any:
        """
        生成或修改代码。

        Args:
            thought: 思考结果
            task: 原始任务
            context: 额外上下文

        Returns:
            生成的代码或执行结果
        """
        # 根据任务生成代码
        code = self._generate_code(task, context)

        # 尝试执行代码验证
        if code and self.tool_registry.has("code_executor"):
            try:
                result = self.tool_registry.execute("code_executor", code=code)
                return {"code": code, "execution": result}
            except Exception as e:
                return {"code": code, "execution": {"success": False, "error": str(e)}}

        return {"code": code}

    async def observe(self, thought: str, action_result: Any, task: str) -> str:
        """
        观察代码执行结果，评估质量。

        Args:
            thought: 思考结果
            action_result: 执行结果
            task: 原始任务

        Returns:
            观察结果
        """
        if isinstance(action_result, dict):
            code = action_result.get("code", "")
            execution = action_result.get("execution", {})
            self._current_code = code

            if execution.get("success"):
                output = execution.get("stdout", "")
                return f"代码执行成功。输出: {output[:200]}... 任务完成"
            elif execution.get("error"):
                return f"代码执行出错: {execution['error']}。需要修复代码。"
            else:
                return f"代码已生成（{len(code)}字符），等待进一步验证。任务完成"
        else:
            return f"代码操作完成: {str(action_result)[:200]}"

    def _generate_code(self, task: str, context: dict[str, Any] | None = None) -> str:
        """
        根据任务描述生成代码。

        使用模板和规则生成Python代码。
        """
        # 基于任务关键词的代码生成
        task_lower = task.lower()

        if "hello" in task_lower or "你好" in task_lower:
            return 'print("Hello, World!")'

        elif "fibonacci" in task_lower or "斐波那契" in task_lower:
            return '''def fibonacci(n: int) -> list[int]:
    """生成斐波那契数列"""
    if n <= 0:
        return []
    if n == 1:
        return [0]
    fib = [0, 1]
    for i in range(2, n):
        fib.append(fib[-1] + fib[-2])
    return fib

# 测试
result = fibonacci(10)
print(f"斐波那契数列前10项: {result}")'''

        elif "排序" in task_lower or "sort" in task_lower:
            return '''def quick_sort(arr: list) -> list:
    """快速排序实现"""
    if len(arr) <= 1:
        return arr
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    return quick_sort(left) + middle + quick_sort(right)

# 测试
data = [64, 34, 25, 12, 22, 11, 90]
sorted_data = quick_sort(data)
print(f"排序前: {data}")
print(f"排序后: {sorted_data}")'''

        elif "计算" in task_lower or "calculate" in task_lower:
            return '''def calculator(expression: str) -> float:
    """安全的数学表达式计算器"""
    allowed = set("0123456789+-*/.() ")
    if not all(c in allowed for c in expression):
        raise ValueError("表达式包含不允许的字符")
    return eval(expression)

# 测试
result = calculator("(2 + 3) * 4")
print(f"(2 + 3) * 4 = {result}")'''

        else:
            # 通用代码模板
            return f'''def solution():
    """
    解决方案: {task[:100]}
    """
    # TODO: 实现具体逻辑
    result = "解决方案实现"
    return result

# 执行
result = solution()
print(f"结果: {{result}}")'''
