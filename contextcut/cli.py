"""ContextCut CLI."""

from __future__ import annotations

import asyncio
import importlib.util
import inspect
import sys
from pathlib import Path

import click

from contextcut.exporters import export
from contextcut.patchers import apply_patches
from contextcut.profiler import profile
from contextcut.report import print_report
from contextcut.wrapper import get_run


def _load_agent(path: str):
    p = Path(path)
    spec = importlib.util.spec_from_file_location("agent_mod", p)
    if not spec or not spec.loader:
        raise click.ClickException(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in ("run_agent", "main", "agent", "run"):
        if hasattr(mod, name) and callable(getattr(mod, name)):
            return getattr(mod, name)
    for name, obj in inspect.getmembers(mod):
        if callable(obj) and not name.startswith("_"):
            return obj
    raise click.ClickException(f"No agent callable in {path}")


async def _run(file: str, task: str, model: str):
    from contextcut.testing import MockLLMInterceptor
    import contextcut.testing as t

    agent = _load_agent(file)
    async with MockLLMInterceptor(model=model) as mi:
        t._active_mock_interceptor = mi
        try:
            if inspect.iscoroutinefunction(agent):
                await agent(task)
            else:
                agent(task)
        finally:
            t._active_mock_interceptor = None
        intercepts = mi.get_intercepts()
        report = profile(mi.get_intercepts(), agent_name=agent.__name__, model=model)
        from contextcut import wrapper as w

        w._intercept_store[report.run_id] = intercepts
        return report


@click.group()
def cli():
    """ContextCut — Agent context budget profiler."""


@cli.command()
@click.option("--file", "file_path", required=True)
@click.option("--task", required=True)
@click.option("--model", default="mock")
@click.option("--export", "export_fmt", default="")
@click.option("--output-dir", default="./contextcut_reports")
@click.option("--auto-patch", is_flag=True)
@click.option("--no-dashboard", is_flag=True)
@click.option("--verbose/--no-verbose", default=True)
def analyze(file_path, task, model, export_fmt, output_dir, auto_patch, no_dashboard, verbose):
    report = asyncio.run(_run(file_path, task, model))
    from contextcut import wrapper as w

    w._run_store[report.run_id] = report
    if verbose:
        print_report(report)
    if export_fmt:
        for p in export( report, formats=export_fmt.split(","), output_dir=output_dir):
            click.echo(f"Exported: {p}")
    if auto_patch:
        patched, _ = apply_patches([], report.issues, model=model, apply=True)
        after = profile(patched, agent_name=report.agent_name, model=model)
        click.echo(f"Before: {report.total_tokens:,} → After: {after.total_tokens:,}")


@cli.command()
@click.option("--run-id", required=True)
@click.option("--apply", is_flag=True)
def patch(run_id, apply):
    report = get_run(run_id)
    if not report:
        raise click.ClickException(f"Run not found: {run_id}")
    _, results = apply_patches([], report.issues, model=report.model, apply=apply)
    click.echo(f"{'Applied' if apply else 'Dry-run'}: {len(results)} patches")


@cli.command()
@click.option("--before", required=True)
@click.option("--after", required=True)
def compare(before, after):
    b, a = get_run(before), get_run(after)
    if not b or not a:
        raise click.ClickException("Run not found")
    saved = b.total_tokens - a.total_tokens
    click.echo(f"Saved {saved:,} tokens ({100*saved/max(b.total_tokens,1):.1f}%)")


@cli.command()
def serve():
    import subprocess
    import webbrowser

    backend = Path(__file__).resolve().parents[1] / "dashboard" / "backend"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd=str(backend),
    )
    webbrowser.open("http://localhost:3000")
    proc.wait()


@cli.command()
def init():
    p = Path(".contextcut.env")
    if p.exists():
        click.echo("Already exists")
        return
    url = click.prompt("Dashboard URL", default="http://localhost:8000")
    model = click.prompt("Default model", default="mock")
    p.write_text(f"CONTEXTCUT_DASHBOARD_URL={url}\nCONTEXTCUT_DEFAULT_MODEL={model}\n")
