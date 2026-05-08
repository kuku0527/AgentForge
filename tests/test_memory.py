"""记忆系统测试"""

import pytest
import tempfile
import os

from agentforge.core.message import Message, MessageType
from agentforge.memory.short_term import ShortTermMemory
from agentforge.memory.long_term import LongTermMemory
from agentforge.memory.working import WorkingMemory


class TestShortTermMemory:
    """短期记忆测试"""

    def test_create(self):
        """测试创建"""
        mem = ShortTermMemory(max_messages=10)
        assert mem.size() == 0

    def test_add_and_retrieve(self):
        """测试添加和检索"""
        mem = ShortTermMemory(max_messages=10)
        msg = Message(content="测试消息", sender="test")
        mem.add(msg)
        assert mem.size() == 1
        messages = mem.retrieve(limit=10)
        assert len(messages) == 1
        assert messages[0].content == "测试消息"

    def test_sliding_window(self):
        """测试滑动窗口淘汰"""
        mem = ShortTermMemory(max_messages=3)
        for i in range(5):
            mem.add(Message(content=f"消息{i}", sender="test"))
        assert mem.size() == 3
        messages = mem.retrieve(limit=10)
        assert messages[0].content == "消息2"  # 最早的两条被淘汰

    def test_token_limit(self):
        """测试token限制"""
        mem = ShortTermMemory(max_messages=100, max_tokens=50)
        # 添加一条很长的消息
        long_content = "很长的内容" * 100
        mem.add(Message(content=long_content, sender="test"))
        # 再添加一条
        mem.add(Message(content="短消息", sender="test"))
        # 应该触发token淘汰
        assert mem.size() <= 2

    def test_get_recent(self):
        """测试获取最近消息"""
        mem = ShortTermMemory(max_messages=10)
        for i in range(5):
            mem.add(Message(content=f"消息{i}", sender="test"))
        recent = mem.get_recent(3)
        assert len(recent) == 3
        assert recent[0].content == "消息2"

    def test_get_by_type(self):
        """测试按类型检索"""
        mem = ShortTermMemory(max_messages=10)
        mem.add(Message(content="任务", sender="test", type=MessageType.TASK))
        mem.add(Message(content="结果", sender="test", type=MessageType.RESULT))
        mem.add(Message(content="任务2", sender="test", type=MessageType.TASK))

        tasks = mem.get_by_type("task")
        assert len(tasks) == 2

    def test_clear(self):
        """测试清空"""
        mem = ShortTermMemory(max_messages=10)
        mem.add(Message(content="测试"))
        mem.clear()
        assert mem.size() == 0


class TestLongTermMemory:
    """长期记忆测试"""

    def test_create(self):
        """测试创建"""
        mem = LongTermMemory()
        assert mem.size() == 0

    def test_add_and_retrieve(self):
        """测试添加和检索"""
        mem = LongTermMemory()
        mem.add(Message(content="Python编程语言", sender="test"))
        mem.add(Message(content="机器学习算法", sender="test"))
        mem.add(Message(content="深度学习框架", sender="test"))

        assert mem.size() == 3

        # 语义检索
        results = mem.retrieve(query="编程", limit=2)
        assert len(results) > 0

    def test_semantic_search(self):
        """测试语义检索"""
        mem = LongTermMemory()
        mem.add(Message(content="快速排序算法实现", sender="test"))
        mem.add(Message(content="机器学习模型训练", sender="test"))
        mem.add(Message(content="Python数据处理", sender="test"))

        # 搜索与排序相关的
        results = mem.retrieve(query="排序", limit=2)
        assert len(results) > 0
        # 排序相关的结果应该排在前面
        assert "排序" in results[0].content

    def test_max_entries(self):
        """测试最大条目数限制"""
        mem = LongTermMemory(max_entries=3)
        for i in range(5):
            mem.add(Message(content=f"条目{i}", sender="test"))
        assert mem.size() == 3

    def test_persistence(self):
        """测试持久化"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            path = f.name

        try:
            # 写入
            mem = LongTermMemory(storage_path=path)
            mem.add(Message(content="持久化测试", sender="test"))
            mem.save()

            # 重新加载
            mem2 = LongTermMemory(storage_path=path)
            assert mem2.size() == 1
            assert mem2._messages[0].content == "持久化测试"
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_clear(self):
        """测试清空"""
        mem = LongTermMemory()
        mem.add(Message(content="测试"))
        mem.clear()
        assert mem.size() == 0


class TestWorkingMemory:
    """工作记忆测试"""

    def test_create(self):
        """测试创建"""
        mem = WorkingMemory()
        assert mem.size() == 0

    def test_set_get(self):
        """测试设置和获取"""
        mem = WorkingMemory()
        mem.set("key1", "value1")
        assert mem.get("key1") == "value1"
        assert mem.has("key1") is True

    def test_default_value(self):
        """测试默认值"""
        mem = WorkingMemory()
        assert mem.get("不存在", "默认") == "默认"

    def test_delete(self):
        """测试删除"""
        mem = WorkingMemory()
        mem.set("key", "value")
        mem.delete("key")
        assert mem.has("key") is False

    def test_notes(self):
        """测试笔记功能"""
        mem = WorkingMemory()
        mem.add_note("笔记1")
        mem.add_note("笔记2")
        notes = mem.get_notes()
        assert len(notes) == 2

    def test_plan(self):
        """测试计划功能"""
        mem = WorkingMemory()
        mem.set_plan(["步骤1", "步骤2", "步骤3"])

        step = mem.advance_step()
        assert step == "步骤1"
        assert mem.get_current_step() == 1

        step = mem.advance_step()
        assert step == "步骤2"

    def test_subgoal(self):
        """测试子目标"""
        mem = WorkingMemory()
        mem.set_subgoal("完成编码")
        assert mem.get_subgoal() == "完成编码"

    def test_context_string(self):
        """测试上下文字符串"""
        mem = WorkingMemory()
        mem.set("思考", "正在分析问题")
        mem.add_note("第一步完成")

        ctx = mem.to_context_string()
        assert "思考" in ctx
        assert "第一步完成" in ctx

    def test_clear(self):
        """测试清空"""
        mem = WorkingMemory()
        mem.set("key", "value")
        mem.add_note("note")
        mem.clear()
        assert mem.size() == 0
        assert len(mem.get_notes()) == 0

    def test_add_retrieve(self):
        """测试Message接口"""
        mem = WorkingMemory()
        msg = Message(content="测试消息")
        mem.add(msg)
        messages = mem.retrieve(limit=10)
        assert len(messages) == 1
