"""智能体层：编排图、状态、上下文、节点。

编译后的图在 lifespan 中初始化（需先初始化 checkpointer），通过 get_graph() 获取。
"""
from app.agent.context import AgentContext
from app.agent.graph import build_graph
from app.agent.state import AgentState

_graph = None


def get_graph():
    return _graph


def set_graph(compiled) -> None:
    global _graph
    _graph = compiled


__all__ = ["AgentState", "AgentContext", "build_graph", "get_graph", "set_graph"]
