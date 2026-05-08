"""Agent基类测试"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.core.bus import MessageBus


class SimpleAgent(Agent):
    """用于测试的简单Agent实现"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.think_called = 0
        self.act_called = 0
        self.observe_called = 0

    async def think(self, task, context=None):
        self.think_called += 1
        return f"思考: {task}"

    async def act(self, thought, task, context=None):
        self.act_called += 1
        return f"执行结果: {thought}"

    async def observe(self, thought, action_result, task):
        self.observe_called += 1
        return f"观察完成: {action_result}"


class TestAgent:
    """Agent基类测试"""

    def test_agent_creation(self):
        """测试Agent创建"""
        agent = SimpleAgent(name="test_agent", description="测试Agent")
        assert agent.name == "test_agent"
        assert agent.config.description == "测试Agent"

    def test_agent_with_memory(self):
        """测试Agent带记忆创建"""
        from agentforge.memory.short_term import ShortTermMemory
        memory = ShortTermMemory(max_messages=10)
        agent = SimpleAgent(name="test", memory=memory)
        assert agent.memory is memory

    def test_agent_with_tools(self):
        """测试Agent带工具创建"""
        from agentforge.tools.base import Tool, ToolParameter

        class TestTool(Tool):
            @property
            def name(self):
                return "test_tool"

            @property
            def description(self):
                return "测试工具"

            def execute(self, **kwargs):
                return "tool_result"

        tool = TestTool()
        agent = SimpleAgent(name="test", tools=[tool])
        assert agent.tool_registry.has("test_tool")

    @pytest.mark.asyncio
    async def test_agent_run(self):
        """测试Agent执行任务"""
        agent = SimpleAgent(name="test", max_iterations=2)
        result = await agent.run("测试任务")
        assert agent.think_called == 2
        assert agent.act_called == 2
        assert agent.observe_called == 2

    @pytest.mark.asyncio
    async def test_agent_messaging(self):
        """测试Agent消息发送"""
        bus = MessageBus()
        agent1 = SimpleAgent(name="agent1", bus=bus)
        agent2 = SimpleAgent(name="agent2", bus=bus)

        await agent1.send_message("agent2", "你好")
        assert agent1.lifecycle.metrics.messages_sent == 1

    @pytest.mark.asyncio
    async def test_agent_broadcast(self):
        """测试Agent广播消息"""
        bus = MessageBus()
        agent = SimpleAgent(name="broadcaster", bus=bus)
        await agent.broadcast("广播消息")
        assert agent.lifecycle.metrics.messages_sent == 1

    def test_agent_memory_context(self):
        """测试获取记忆上下文"""
        agent = SimpleAgent(name="test")
        agent.memory.add(Message(content="测试消息", sender="user"))
        context = agent.get_memory_context()
        assert len(context) > 0

    def test_agent_reset(self):
        """测试Agent重置"""
        agent = SimpleAgent(name="test")
        agent.memory.add(Message(content="测试"))
        agent.working_memory.set("key", "value")
        agent.reset()
        assert agent.memory.size() == 0
        assert agent.working_memory.size() == 0
