"""
ContextCut + LangGraph Example
Requires: OPENAI_API_KEY in environment
Run: python examples/langgraph_example.py
"""

import asyncio
import os
import sys

if not os.getenv("OPENAI_API_KEY"):
    print("Skipping langgraph example: OPENAI_API_KEY not set")
    sys.exit(0)

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

import contextcut
from contextcut.integrations.langgraph import LangGraphContextCutCallback


@tool
def search_database(query: str) -> str:
    """Search the internal knowledge base for relevant information."""
    return f"Found 3 results for: {query}"


@tool
def calculate_metrics(data: str) -> str:
    """Calculate business metrics from raw data."""
    return f"Metrics calculated: revenue +15%, units +8%"


@tool
def generate_report(metrics: str, format: str = "markdown") -> str:
    """Generate a formatted report from calculated metrics."""
    return f"# Q4 Report\n{metrics}"


async def main():
    llm = ChatOpenAI(model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY"))
    tools = [search_database, calculate_metrics, generate_report]
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state):
        return {"messages": [llm_with_tools.invoke(state["messages"])]}

    from typing import Annotated, TypedDict

    from langchain_core.messages import AnyMessage
    from langgraph.graph.message import add_messages

    class AgentState(TypedDict):
        messages: Annotated[list[AnyMessage], add_messages]

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent", lambda s: "tools" if s["messages"][-1].tool_calls else END
    )
    graph.add_edge("tools", "agent")
    app = graph.compile()

    callback = LangGraphContextCutCallback(model="gpt-4o")
    await app.ainvoke(
        {"messages": [HumanMessage(content="Analyze Q4 sales and generate a report")]},
        config={"callbacks": [callback]},
    )

    report = contextcut.profile(callback.get_intercepts(), agent_name="sales-agent")
    contextcut.print_report(report)
    contextcut.export(report, formats=["html"], output_dir="./reports")


if __name__ == "__main__":
    asyncio.run(main())
