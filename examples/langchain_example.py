"""LangChain example — requires OPENAI_API_KEY."""

import asyncio
import os
import sys

if not os.getenv("OPENAI_API_KEY"):
    print("Skipping: OPENAI_API_KEY not set")
    sys.exit(0)

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

import contextcut
from contextcut.integrations.langchain import LangChainContextCutCallback


async def main():
    llm = ChatOpenAI(model="gpt-4o")
    callback = LangChainContextCutCallback(model="gpt-4o")
    await llm.ainvoke(
        [HumanMessage(content="What is context window optimization?")],
        config={"callbacks": [callback]},
    )
    report = contextcut.profile(callback.get_intercepts(), agent_name="langchain-agent")
    contextcut.print_report(report)


if __name__ == "__main__":
    asyncio.run(main())
