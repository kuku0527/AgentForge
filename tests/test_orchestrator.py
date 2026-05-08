"""编排器测试"""

import asyncio
import pytest

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.orchestrator.sequential import SequentialOrchestrator
from agentforge.orchestrator.parallel import ParallelOrchestrator
from agentforge.orchestrator.debate import DebateOrchestrator
from agentforge.orchestrator.voting import VotingOrchestrator


class SimpleTestAgent(Agent):
    """用于测试的简单Agent"""

    def __init__(self, response: str = "测试响应", **kwargs):
        super().__init__(**kwargs)
        self._response = response

    async def think(self, task, context=None):
        return f"思考: {task}"

    async def act(self, thought, task, context=None):
        return self._response

    async def observe(self, thought, action_result, task):
        return f"{self._response} - 任务完成"


class TestSequentialOrchestrator:
    """串行编排器测试"""

    @pytest.mark.asyncio
    async def test_basic_sequential(self):
        """测试基本串行执行"""
        agent1 = SimpleTestAgent(name="agent1", response="Agent1输出")
        agent2 = SimpleTestAgent(name="agent2", response="Agent2输出")

        orch = SequentialOrchestrator()
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("测试任务")
        assert result.success is True
        assert "agent1" in result.agent_outputs
        assert "agent2" in result.agent_outputs

    @pytest.mark.asyncio
    async def test_empty_orchestrator(self):
        """测试空编排器"""
        orch = SequentialOrchestrator()
        result = await orch.orchestrate("测试任务")
        assert result.success is False

    @pytest.mark.asyncio
    async def test_agent_output_passing(self):
        """测试Agent间输出传递"""
        agent1 = SimpleTestAgent(name="agent1", response="前置结果")
        agent2 = SimpleTestAgent(name="agent2", response="后续结果")

        orch = SequentialOrchestrator(pass_intermediate=True)
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("测试任务")
        assert result.success is True
        assert result.final_output == "后续结果 - 任务完成"


class TestParallelOrchestrator:
    """并行编排器测试"""

    @pytest.mark.asyncio
    async def test_basic_parallel(self):
        """测试基本并行执行"""
        agent1 = SimpleTestAgent(name="agent1", response="并行输出1")
        agent2 = SimpleTestAgent(name="agent2", response="并行输出2")

        orch = ParallelOrchestrator()
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("测试任务")
        assert result.success is True
        assert len(result.agent_outputs) == 2

    @pytest.mark.asyncio
    async def test_concat_aggregation(self):
        """测试拼接聚合策略"""
        agent1 = SimpleTestAgent(name="agent1", response="结果A")
        agent2 = SimpleTestAgent(name="agent2", response="结果B")

        orch = ParallelOrchestrator(aggregation_strategy="concat")
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("测试任务")
        assert "结果A" in result.final_output
        assert "结果B" in result.final_output

    @pytest.mark.asyncio
    async def test_best_aggregation(self):
        """测试最优聚合策略"""
        agent1 = SimpleTestAgent(name="agent1", response="短")
        agent2 = SimpleTestAgent(name="agent2", response="这是一个更长更详细的输出内容")

        orch = ParallelOrchestrator(aggregation_strategy="best")
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("测试任务")
        assert "更长更详细" in result.final_output


class TestDebateOrchestrator:
    """辩论编排器测试"""

    @pytest.mark.asyncio
    async def test_basic_debate(self):
        """测试基本辩论"""
        agent1 = SimpleTestAgent(name="支持者", response="我认为方案A更好")
        agent2 = SimpleTestAgent(name="反对者", response="我认为方案B更好")

        orch = DebateOrchestrator(max_rounds=2)
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("选择最佳方案")
        assert result.success is True
        assert "debate_history" in result.metadata

    @pytest.mark.asyncio
    async def test_single_agent_debate(self):
        """测试单Agent辩论（应失败）"""
        agent = SimpleTestAgent(name="solo", response="观点")

        orch = DebateOrchestrator()
        orch.add_agent(agent)

        result = await orch.orchestrate("辩论主题")
        assert result.success is False


class TestVotingOrchestrator:
    """投票编排器测试"""

    @pytest.mark.asyncio
    async def test_basic_voting(self):
        """测试基本投票"""
        agent1 = SimpleTestAgent(name="voter1", response="方案A")
        agent2 = SimpleTestAgent(name="voter2", response="方案A")
        agent3 = SimpleTestAgent(name="voter3", response="方案B")

        orch = VotingOrchestrator(voting_strategy="majority")
        orch.add_agent(agent1)
        orch.add_agent(agent2)
        orch.add_agent(agent3)

        result = await orch.orchestrate("选择方案")
        assert result.success is True
        assert "winner" in result.results

    @pytest.mark.asyncio
    async def test_unanimous_voting(self):
        """测试一致投票"""
        agent1 = SimpleTestAgent(name="voter1", response="同意")
        agent2 = SimpleTestAgent(name="voter2", response="同意")

        orch = VotingOrchestrator(voting_strategy="unanimous")
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("是否同意")
        assert result.success is True
        assert result.results.get("is_decisive") is True

    @pytest.mark.asyncio
    async def test_weighted_voting(self):
        """测试加权投票"""
        agent1 = SimpleTestAgent(name="expert", response="方案A")
        agent2 = SimpleTestAgent(name="novice", response="方案B")

        orch = VotingOrchestrator(
            voting_strategy="weighted",
            agent_weights={"expert": 3.0, "novice": 1.0},
        )
        orch.add_agent(agent1)
        orch.add_agent(agent2)

        result = await orch.orchestrate("技术决策")
        assert result.success is True
