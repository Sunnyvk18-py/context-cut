"""Rich terminal report output."""

from __future__ import annotations

import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from contextcut.models.report import ContextReport


def _color(score: int) -> str:
    if score < 30:
        return "green"
    if score < 60:
        return "yellow"
    return "red"


def print_report(report: ContextReport, *, verbose: bool = True) -> None:
    is_tty = sys.stdout.isatty()
    console = Console(force_terminal=is_tty, no_color=not is_tty)
    c = _color(report.waste_score)

    summary = (
        f"Run: {report.run_id[:8]}  Model: {report.model}  Agent: {report.agent_name}\n"
        f"Total Tokens: {report.total_tokens:,}  Cost: ${report.total_cost_usd:.4f}  "
        f"Waste Score: [{c}]{report.waste_score}/100[/{c}]"
    )
    console.print(Panel(summary, title="ContextCut Report", border_style="cyan"))

    if verbose and report.nodes:
        console.print("\n[bold]Context Budget Breakdown:[/bold]")
        totals = {
            "System Prompt": sum(n.system_prompt_tokens for n in report.nodes),
            "History": sum(n.history_tokens for n in report.nodes),
            "Tool Schemas": sum(n.tool_schema_tokens for n in report.nodes),
            "RAG Context": sum(n.rag_tokens for n in report.nodes),
            "Actual Task": sum(n.actual_task_tokens for n in report.nodes),
        }
        total = max(sum(totals.values()), 1)
        colors = ["red", "orange1", "yellow", "magenta", "green"]
        for (name, val), color in zip(totals.items(), colors):
            console.print(f"  [{color}]{name:14}[/{color}] {val:>7,} ({100 * val // total:>2}%)")

        table = Table(title="Node Budget")
        for col in ["Node", "System", "History", "Tools", "RAG", "Task", "Total"]:
            table.add_column(col, justify="right" if col != "Node" else "left")
        for n in report.nodes:
            t = (
                n.system_prompt_tokens + n.history_tokens + n.tool_schema_tokens
                + n.rag_tokens + n.actual_task_tokens
            )
            table.add_row(
                n.node_name,
                f"{n.system_prompt_tokens:,}",
                f"{n.history_tokens:,}",
                f"{n.tool_schema_tokens:,}",
                f"{n.rag_tokens:,}",
                f"{n.actual_task_tokens:,}",
                f"{t:,}",
            )
        console.print(table)

    if report.issues:
        console.print(f"\n[bold]Issues Found: {len(report.issues)}[/bold]\n")
        for issue in report.issues:
            console.print(f"[{issue.severity.upper()}] {issue.description}")
            console.print(f"  Fix: {issue.fix_suggestion}")
            if issue.auto_patchable:
                console.print("  [green]Auto-patchable[/green]")
            console.print()

    if report.patches_available:
        console.print("[bold]Patches Available:[/bold]")
        for p in report.patches_available:
            console.print(f"  - {p.patcher_name}: saves {p.tokens_saved:,} tokens")
        console.print("\n[dim]Run with --auto-patch to apply fixes automatically[/dim]")

    console.print(
        f"\nPotential savings: {report.estimated_savings_tokens:,} tokens / "
        f"${report.estimated_savings_usd:.4f} per run"
    )
