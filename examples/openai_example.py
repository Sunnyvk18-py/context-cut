"""OpenAI example — requires OPENAI_API_KEY."""

import asyncio
import os
import sys

if not os.getenv("OPENAI_API_KEY"):
    print("Skipping: OPENAI_API_KEY not set")
    sys.exit(0)

import contextcut
from openai import AsyncOpenAI


@contextcut.wrap(model="gpt-4o", verbose=True)
async def run_agent(task: str):
    client = AsyncOpenAI()
    r = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": task},
        ],
    )
    return r.choices[0].message.content


async def main():
    await run_agent("Summarize token optimization best practices in 3 bullets.")


if __name__ == "__main__":
    asyncio.run(main())
