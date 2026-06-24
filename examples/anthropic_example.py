"""Anthropic example — requires ANTHROPIC_API_KEY."""

import asyncio
import os
import sys

if not os.getenv("ANTHROPIC_API_KEY"):
    print("Skipping: ANTHROPIC_API_KEY not set")
    sys.exit(0)

import contextcut
from anthropic import AsyncAnthropic


@contextcut.wrap(model="claude-sonnet-4-6", verbose=True)
async def run_agent(task: str):
    client = AsyncAnthropic()
    r = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=256,
        messages=[{"role": "user", "content": task}],
    )
    return r.content[0].text


async def main():
    await run_agent("List 3 ways to reduce LLM context waste.")


if __name__ == "__main__":
    asyncio.run(main())
