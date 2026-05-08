# AgentForge - 多智能体协作框架

> 基于ReAct、Tree of Thought的多Agent协作系统，支持多种编排模式，让多个AI Agent高效协作完成复杂任务。

## 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                       AgentForge 架构                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    Orchestrator Layer                      │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │  │
│  │  │Sequential│ │ Parallel │ │  Debate  │ │  Voting  │     │  │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘     │  │
│  └───────┼────────────┼────────────┼────────────┼────────────┘  │
│          │            │            │            │                │
│  ┌───────┼────────────┼────────────┼────────────┼────────────┐  │
│  │       ▼            ▼            ▼            ▼            │  │
│  │                   Agent Layer                             │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │  │
│  │  │  Coder   │ │ Reviewer │ │Researcher│ │ Planner  │     │  │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘     │  │
│  └───────┼────────────┼────────────┼────────────┼────────────┘  │
│          │            │            │            │                │
│  ┌───────┼────────────┼────────────┼────────────┼────────────┐  │
│  │       ▼            ▼            ▼            ▼            │  │
│  │                  Core Layer                               │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │  │
│  │  │  Agent   │ │  Message │ │  Memory  │ │  Tools   │     │  │
│  │  │  (ReAct) │ │   Bus    │ │  System  │ │ Registry │     │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘     │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## 核心设计理念

### ReAct (Reasoning + Acting)

ReAct是一种将推理和行动结合的AI Agent框架。每个Agent在执行任务时遵循三阶段循环：

1. **Think（思考）**: 分析当前状态，制定下一步计划
2. **Act（行动）**: 执行具体动作（调用工具、生成文本等）
3. **Observe（观察）**: 观察执行结果，更新内部状态

这种循环让Agent能够像人类一样"想一步、做一步、看一步"，在复杂任务中逐步推进。

### Tree of Thought (ToT)

ToT是一种多路径搜索策略，让Agent能够：
- 同时探索多个可能的思路分支
- 对每个分支进行评估打分
- 选择最有希望的路径继续深入
- 在遇到死胡同时回溯到上一个决策点

这比线性思考更加灵活，特别适合需要创造性解决方案的问题。

### 多Agent协作

单个Agent的能力有限，通过多个专业Agent的协作可以：
- 从不同角度分析问题（多视角）
- 互相质疑和改进（辩论机制）
- 并行处理独立子任务（效率提升）
- 集体决策（投票机制）

## 安装方法

```bash
# 克隆项目
git clone https://github.com/your-username/AgentForge.git
cd AgentForge

# 安装依赖
pip install -r requirements.txt

# 或者以开发模式安装
pip install -e .
```

## 快速开始

以下代码展示了如何在30行内使用AgentForge完成一个代码审查任务：

```python
import asyncio
from agentforge.agents.coder import CoderAgent
from agentforge.agents.reviewer import ReviewerAgent
from agentforge.orchestrator.sequential import SequentialOrchestrator

async def main():
    # 创建Agent
    coder = CoderAgent(name="coder")
    reviewer = ReviewerAgent(name="reviewer")

    # 创建编排器
    pipeline = SequentialOrchestrator()
    pipeline.add_agent(coder)
    pipeline.add_agent(reviewer)

    # 执行任务
    result = await pipeline.orchestrate("实现一个快速排序算法")

    print(f"成功: {result.success}")
    print(f"结果: {result.final_output[:500]}")

if __name__ == "__main__":
    asyncio.run(main())
```

## 核心概念详解

### Agent（智能体）

Agent是AgentForge的基本执行单元，每个Agent都实现了ReAct三阶段循环：

```python
from agentforge.core.agent import Agent

class MyAgent(Agent):
    async def think(self, task, context=None):
        # 分析任务，制定计划
        return "我打算这样做..."

    async def act(self, thought, task, context=None):
        # 执行动作
        return "执行结果"

    async def observe(self, thought, action_result, task):
        # 观察结果，决定是否继续
        return "观察总结"
```

Agent支持：
- **工具绑定**: 通过ToolRegistry注册和调用外部工具
- **记忆注入**: 自动将历史记忆注入到上下文中
- **消息通信**: 通过MessageBus与其他Agent通信

### Memory（记忆系统）

AgentForge提供三种记忆类型：

| 类型 | 用途 | 特点 |
|------|------|------|
| ShortTermMemory | 短期对话历史 | 滑动窗口，token限制 |
| LongTermMemory | 长期知识存储 | 向量检索，支持持久化 |
| WorkingMemory | 推理过程暂存 | 键值对，临时存储 |

```python
from agentforge.memory import ShortTermMemory, LongTermMemory, WorkingMemory

# 短期记忆：保留最近50条消息
short_mem = ShortTermMemory(max_messages=50)

# 长期记忆：支持语义检索和持久化
long_mem = LongTermMemory(storage_path="./memory.json")

# 工作记忆：暂存推理中间结果
work_mem = WorkingMemory()
work_mem.set("current_step", 2)
work_mem.add_note("发现了一个重要线索")
```

### Tool（工具系统）

工具是Agent执行具体操作的能力单元：

```python
from agentforge.tools import tool, ToolRegistry

# 方式1: 使用装饰器定义工具
@tool(name="calculator", description="数学计算器")
def calculator(expression: str) -> str:
    """计算数学表达式"""
    return str(eval(expression))

# 方式2: 继承Tool基类
from agentforge.tools.base import Tool, ToolParameter

class MyTool(Tool):
    @property
    def name(self):
        return "my_tool"

    @property
    def description(self):
        return "我的工具"

    def execute(self, **kwargs):
        return "工具执行结果"

# 注册工具
registry = ToolRegistry()
registry.register(MyTool())
registry.register_function(calculator)
```

### Orchestrator（编排器）

编排器负责协调多个Agent的协作：

#### Sequential（串行编排）
按顺序执行，前一个Agent的输出作为后一个的输入：
```
Task → Agent1 → Agent2 → Agent3 → Result
```

#### Parallel（并行编排）
同时执行多个Agent，汇总结果：
```
         ┌→ Agent1 ─┐
Task ────┼→ Agent2 ─┼──→ Aggregate → Result
         └→ Agent3 ─┘
```

#### Debate（辩论模式）
多Agent轮流辩论，迭代改进：
```
Round 1: Agent1提出观点 → Agent2评价 → Agent1改进
Round 2: Agent2提出观点 → Agent1评价 → Agent2改进
...
Final: 综合双方观点 → Result
```

#### Voting（投票模式）
多Agent独立投票，多数决：
```
Agent1 ──→ 投票A ─┐
Agent2 ──→ 投票A ─┼──→ 统计 → 最终决策
Agent3 ──→ 投票B ─┘
```

## API参考

### Agent

```python
class Agent(ABC):
    def __init__(self, name, description, system_prompt, memory, bus, tools, max_iterations, verbose)
    async def run(self, task, context) -> str          # 执行任务主循环
    async def think(self, task, context) -> str         # Think阶段
    async def act(self, thought, task, context) -> Any  # Act阶段
    async def observe(self, thought, action_result, task) -> str  # Observe阶段
    async def send_message(self, receiver, content, ...) -> None  # 发送消息
    async def broadcast(self, content, ...) -> None     # 广播消息
    def use_tool(self, tool_name, **kwargs) -> Any      # 调用工具
    def get_memory_context(self, limit) -> list         # 获取记忆上下文
```

### Message

```python
class Message(BaseModel):
    id: str              # 消息ID
    type: MessageType    # 消息类型
    sender: str          # 发送者
    receiver: str|None   # 接收者
    topic: str           # 主题
    content: Any         # 内容
    metadata: dict       # 元数据
    timestamp: datetime  # 时间戳
    parent_id: str|None  # 父消息ID
```

### MessageBus

```python
class MessageBus:
    def subscribe(self, topic, handler, subscriber) -> None
    def register_agent(self, agent_name, handler) -> None
    async def publish(self, message) -> None
    def get_history(self, topic, sender, msg_type, limit) -> list
```

### Memory

```python
class Memory(ABC):
    def add(self, message) -> None
    def retrieve(self, query, limit) -> list
    def clear(self) -> None
    def size(self) -> int
```

### Tool

```python
class Tool(ABC):
    name: str               # 工具名称
    description: str        # 工具描述
    parameters: list        # 参数定义
    def execute(self, **kwargs) -> Any  # 执行
    def get_schema(self) -> ToolSchema  # 获取Schema
```

### Orchestrator

```python
class Orchestrator(ABC):
    def add_agent(self, agent) -> None
    def add_agents(self, agents) -> None
    async def orchestrate(self, task, context) -> OrchestrationResult
```

## 高级用法

### 自定义Agent

```python
from agentforge.core.agent import Agent
from agentforge.tools.registry import tool

# 定义专用工具
@tool(name="sql_query", description="执行SQL查询")
def sql_query(query: str) -> str:
    # 实现SQL查询
    return "查询结果"

class DataAnalystAgent(Agent):
    """数据分析Agent"""

    def __init__(self, **kwargs):
        super().__init__(
            name="data_analyst",
            description="数据分析专家",
            system_prompt="你是数据分析专家，擅长SQL查询和数据可视化。",
            **kwargs,
        )
        self.tool_registry.register_function(sql_query)

    async def think(self, task, context=None):
        return f"分析数据需求: {task}"

    async def act(self, thought, task, context=None):
        # 使用SQL工具查询数据
        result = self.use_tool("sql_query", query="SELECT * FROM users LIMIT 10")
        return result

    async def observe(self, thought, action_result, task):
        return f"查询结果: {action_result}"
```

### 自定义编排策略

```python
from agentforge.orchestrator.base import Orchestrator, OrchestrationResult

class PipelineOrchestrator(Orchestrator):
    """管道编排器：支持条件分支"""

    async def orchestrate(self, task, context=None):
        results = {}
        current_input = task

        for agent in self._agents:
            output = await agent.run(current_input, context)
            results[agent.name] = output

            # 根据输出决定是否继续
            if "需要人工审核" in output:
                break

            current_input = output

        return OrchestrationResult(
            success=True,
            final_output=current_input,
            agent_outputs=results,
        )
```

### 使用Tree of Thought规划

```python
from agentforge.planner.tree_of_thought import TreeOfThoughtPlanner
from agentforge.agents.planner_agent import PlannerAgent

# 创建使用ToT的规划Agent
tot_planner = TreeOfThoughtPlanner(
    max_depth=5,        # 最大搜索深度
    max_breadth=3,      # 每层最大分支数
    score_threshold=0.3 # 剪枝阈值
)

planner = PlannerAgent(
    name="strategic_planner",
    planner=tot_planner,
)

# 执行复杂规划任务
result = await planner.run("设计一个分布式缓存系统")
```

## 架构设计决策说明

### 1. 为什么选择ReAct而非纯Chain-of-Thought?

纯CoT只进行推理不执行动作，限制了Agent与环境交互的能力。ReAct交替进行推理和行动，让Agent能够：
- 根据环境反馈调整策略
- 使用工具获取实时信息
- 在执行过程中持续学习

### 2. 为什么需要三种记忆类型?

不同类型的记忆服务于不同的认知需求：
- **短期记忆**：保持对话连贯性，类似人类的工作记忆
- **长期记忆**：存储历史知识和经验，支持语义检索
- **工作记忆**：暂存推理过程，类似人类的"草稿纸"

### 3. 消息总线的设计选择

采用发布-订阅模式而非直接调用，因为：
- 解耦Agent间的依赖关系
- 支持一对多通信（广播）
- 便于添加中间件（日志、监控）
- 支持异步事件驱动

### 4. 编排器的可扩展性

编排器采用策略模式，每种编排策略独立实现，可以：
- 根据任务特性选择最合适的编排方式
- 混合使用多种编排策略（如先并行后串行）
- 轻松添加新的编排模式

## 性能对比

| 特性 | AgentForge | AutoGen | CrewAI |
|------|:----------:|:-------:|:------:|
| **核心架构** | | | |
| ReAct循环 | ✅ | ✅ | ✅ |
| Tree of Thought | ✅ | ❌ | ❌ |
| 消息总线 | ✅ | ✅ | ❌ |
| **记忆系统** | | | |
| 短期记忆 | ✅ | ✅ | ✅ |
| 长期记忆(向量) | ✅ | ✅ | ✅ |
| 工作记忆 | ✅ | ❌ | ❌ |
| **编排模式** | | | |
| 串行编排 | ✅ | ✅ | ✅ |
| 并行编排 | ✅ | ✅ | ✅ |
| 辩论模式 | ✅ | ✅ | ❌ |
| 投票模式 | ✅ | ❌ | ❌ |
| **工具系统** | | | |
| 装饰器注册 | ✅ | ❌ | ✅ |
| 自动Schema | ✅ | ✅ | ✅ |
| **其他** | | | |
| 异步支持 | ✅ | ✅ | ❌ |
| 类型注解 | ✅ | 部分 | 部分 |
| Pydantic验证 | ✅ | ✅ | ✅ |
| 中文文档 | ✅ | ❌ | ❌ |
| 轻量级 | ✅ | ❌ | ✅ |

## 项目结构

```
AgentForge/
├── README.md                    # 项目文档
├── requirements.txt             # 依赖列表
├── setup.py                     # 安装配置
├── agentforge/
│   ├── __init__.py
│   ├── core/                    # 核心模块
│   │   ├── agent.py            # Agent基类(ReAct循环)
│   │   ├── message.py          # 消息类型定义
│   │   ├── bus.py              # 消息总线(发布-订阅)
│   │   └── lifecycle.py        # 生命周期管理
│   ├── memory/                  # 记忆系统
│   │   ├── base.py             # 记忆接口
│   │   ├── short_term.py       # 短期记忆(滑动窗口)
│   │   ├── long_term.py        # 长期记忆(向量检索)
│   │   └── working.py          # 工作记忆(Scratchpad)
│   ├── planner/                 # 规划器
│   │   ├── base.py             # 规划器接口
│   │   ├── replan.py           # 动态重规划
│   │   └── tree_of_thought.py  # Tree of Thought搜索
│   ├── tools/                   # 工具系统
│   │   ├── base.py             # 工具基类
│   │   ├── registry.py         # 工具注册表
│   │   ├── code_executor.py    # 代码执行工具
│   │   ├── web_search.py       # 网络搜索工具
│   │   └── file_ops.py         # 文件操作工具
│   ├── agents/                  # 内置Agent
│   │   ├── coder.py            # 程序员Agent
│   │   ├── reviewer.py         # 代码审查Agent
│   │   ├── researcher.py       # 研究员Agent
│   │   └── planner_agent.py    # 规划Agent
│   └── orchestrator/            # 编排器
│       ├── base.py             # 编排器接口
│       ├── sequential.py       # 串行编排
│       ├── parallel.py         # 并行编排
│       ├── debate.py           # 辩论模式
│       └── voting.py           # 投票模式
├── examples/                    # 示例
│   ├── code_review.py          # 代码审查示例
│   ├── research_report.py      # 研究报告示例
│   └── collaborative_coding.py # 协作编程示例
└── tests/                       # 测试
    ├── test_agent.py
    ├── test_memory.py
    └── test_orchestrator.py
```

## 许可证

MIT License

## 致谢

- [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)
- [Tree of Thoughts: Deliberate Problem Solving with Large Language Models](https://arxiv.org/abs/2305.10601)
- [AutoGen](https://github.com/microsoft/autogen)
- [CrewAI](https://github.com/crewAIInc/crewAI)
