"""
ContextCut — No API Key Example
Run: python examples/no_api_key_example.py
"""

import asyncio

import contextcut
from contextcut.testing import MockLLM


async def main():
    llm = MockLLM(
        model="gpt-4o",
        simulate_history_bloat=True,
        simulate_tool_bloat=True,
        simulate_redundant_context=True,
    )

    @contextcut.wrap(model="gpt-4o", verbose=True, export=["html"])
    async def run_agent(task: str):
        for _step in range(3):
            await llm.chat(
                [
                    {"role": "system", "content": "You are a helpful assistant. " * 50},
                    *llm.get_history(),
                    {"role": "user", "content": task},
                ],
                tools=llm.get_bloated_tool_schemas(),
            )
        return "done"

    await run_agent("Analyze our Q4 sales performance")
    report = contextcut.get_last_report()
    assert report is not None

    print(f"\nWaste Score: {report.waste_score}/100")
    print(f"Wasted Tokens: {report.estimated_savings_tokens:,}")
    print(f"Potential Savings: ${report.estimated_savings_usd:.4f} per run")
    print(f"Issues Found: {len(report.issues)}")
    for issue in report.issues:
        print(f"  [{issue.severity.upper()}] {issue.description}")
        print(f"  Fix: {issue.fix_suggestion}")


if __name__ == "__main__":
    asyncio.run(main())
