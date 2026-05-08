"""
AgentForge - 多智能体协作框架

基于ReAct、Tree of Thought等先进理念的多Agent协作系统。
支持多种编排模式：串行、并行、辩论、投票。
"""

__version__ = "0.1.0"

from agentforge.core.agent import Agent
from agentforge.core.message import Message, MessageType
from agentforge.core.bus import MessageBus
from agentforge.core.lifecycle import LifecycleManager, AgentState
from agentforge.memory.base import Memory
from agentforge.memory.short_term import ShortTermMemory
from agentforge.memory.long_term import LongTermMemory
from agentforge.memory.working import WorkingMemory
from agentforge.planner.base import Planner
from agentforge.planner.replan import RePlanner
from agentforge.planner.tree_of_thought import TreeOfThoughtPlanner
from agentforge.tools.base import Tool
from agentforge.tools.registry import ToolRegistry, tool
from agentforge.orchestrator.base import Orchestrator
from agentforge.orchestrator.sequential import SequentialOrchestrator
from agentforge.orchestrator.parallel import ParallelOrchestrator
from agentforge.orchestrator.debate import DebateOrchestrator
from agentforge.orchestrator.voting import VotingOrchestrator

__all__ = [
    "Agent",
    "Message",
    "MessageType",
    "MessageBus",
    "LifecycleManager",
    "AgentState",
    "Memory",
    "ShortTermMemory",
    "LongTermMemory",
    "WorkingMemory",
    "Planner",
    "RePlanner",
    "TreeOfThoughtPlanner",
    "Tool",
    "ToolRegistry",
    "tool",
    "Orchestrator",
    "SequentialOrchestrator",
    "ParallelOrchestrator",
    "DebateOrchestrator",
    "VotingOrchestrator",
]
