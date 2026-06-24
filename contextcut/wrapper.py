"""ContextCut wrapper and public API helpers."""

from __future__ import annotations

import asyncio
import functools
import inspect
import os
from contextlib import asynccontextmanager
from typing import Any, Callable, TypeVar

import httpx

from contextcut.exporters import export
from contextcut.models.report import ContextReport, LLMIntercept
from contextcut.patchers import apply_patches
from contextcut.profiler import profile
from contextcut.report import print_report
from contextcut.testing import MockLLMInterceptor

F = TypeVar("F", bound=Callable[..., Any])

_last_report: ContextReport | None = None
_run_store: dict[str, ContextReport] = {}
_intercept_store: dict[str, list[LLMIntercept]] = {}


def get_last_report() -> ContextReport | None:
    return _last_report


def get_run(run_id: str) -> ContextReport | None:
    for r in _run_store.values():
        if r.run_id.startswith(run_id) or r.run_id == run_id:
            return r
    return _run_store.get(run_id)


class ProfileSession:
    def __init__(self) -> None:
        self.intercepts: list[LLMIntercept] = []
        self.report: ContextReport | None = None

    async def __aenter__(self) -> ProfileSession:
        return self

    async def __aexit__(self, *args: Any) -> None:
        pass


@asynccontextmanager
async def profile_session(agent_name: str = "agent", model: str = "gpt-4o"):
    session = ProfileSession()
    async with MockLLMInterceptor(model=model) as mi:
        import contextcut.testing as t

        t._active_mock_interceptor = mi
        try:
            yield session
        finally:
            t._active_mock_interceptor = None
            session.intercepts = mi.get_intercepts()
            session.report = profile(session.intercepts, agent_name=agent_name, model=model)


class ContextCutWrapper:
    def __init__(
        self,
        agent: Any = None,
        *,
        model: str = "gpt-4o",
        dashboard_url: str | None = None,
        auto_patch: bool = False,
        export_formats: list[str] | None = None,
        export_dir: str = "./contextcut_reports",
        verbose: bool = True,
        agent_name: str = "agent",
    ) -> None:
        self.agent = agent
        self.model = model
        self.dashboard_url = dashboard_url or os.getenv("CONTEXTCUT_DASHBOARD_URL")
        self.auto_patch = auto_patch
        self.export_formats = export_formats or []
        self.export_dir = export_dir
        self.verbose = verbose
        self.agent_name = agent_name

    def _finalize(self, intercepts: list[LLMIntercept]) -> ContextReport:
        global _last_report
        report = profile(intercepts, agent_name=self.agent_name, model=self.model)

        if self.auto_patch and report.issues:
            patched, _ = apply_patches(
                intercepts, report.issues, model=self.model, apply=True
            )
            after = profile(patched, agent_name=self.agent_name, model=self.model)
            if self.verbose:
                print_report(report)
                print(f"\n[Auto-patch] After: {after.total_tokens:,} tokens "
                      f"(saved {report.total_tokens - after.total_tokens:,})")
            report = after

        _last_report = report
        _run_store[report.run_id] = report
        _intercept_store[report.run_id] = intercepts

        if self.verbose and not self.auto_patch:
            print_report(report)

        if self.export_formats:
            export(report, formats=self.export_formats, output_dir=self.export_dir)

        if self.dashboard_url:
            try:
                httpx.post(
                    f"{self.dashboard_url.rstrip('/')}/api/ingest",
                    json=report.model_dump_json_safe(),
                    timeout=5.0,
                )
            except Exception:
                pass
        return report


def wrap(
    _func: F | None = None,
    *,
    model: str = "gpt-4o",
    dashboard_url: str | None = None,
    auto_patch: bool = False,
    export: list[str] | None = None,
    export_dir: str = "./contextcut_reports",
    verbose: bool = True,
    agent_name: str | None = None,
) -> F | Callable[[F], F]:
    def decorator(func: F) -> F:
        cfg = ContextCutWrapper(
            model=model,
            dashboard_url=dashboard_url,
            auto_patch=auto_patch,
            export_formats=export,
            export_dir=export_dir,
            verbose=verbose,
            agent_name=agent_name or func.__name__,
        )

        if inspect.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                async with MockLLMInterceptor(model=model) as mi:
                    import contextcut.testing as t

                    t._active_mock_interceptor = mi
                    try:
                        from contextcut.integrations.openai import OpenAIInterceptor
                        from contextcut.integrations.anthropic import AnthropicInterceptor

                        async with OpenAIInterceptor(model=model):
                            async with AnthropicInterceptor(model=model):
                                result = await func(*args, **kwargs)
                    finally:
                        t._active_mock_interceptor = None
                    intercepts = mi.get_intercepts()
                    cfg._finalize(intercepts)
                    return result

            return async_wrapper  # type: ignore

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            result = func(*args, **kwargs)
            cfg._finalize([])
            return result

        return sync_wrapper  # type: ignore

    if _func is not None:
        return decorator(_func)
    return decorator


async def analyze(
    agent: Callable[..., Any],
    task: str,
    *,
    model: str = "gpt-4o",
    agent_name: str = "agent",
    verbose: bool = True,
) -> ContextReport:
    async with MockLLMInterceptor(model=model) as mi:
        import contextcut.testing as t

        t._active_mock_interceptor = mi
        try:
            if inspect.iscoroutinefunction(agent):
                await agent(task)
            else:
                agent(task)
        finally:
            t._active_mock_interceptor = None
        report = profile(mi.get_intercepts(), agent_name=agent_name, model=model)
        if verbose:
            print_report(report)
        global _last_report
        _last_report = report
        _run_store[report.run_id] = report
        _intercept_store[report.run_id] = mi.get_intercepts()
        return report


def patch_run(run_id: str, *, apply: bool = False) -> ContextReport | None:
    report = get_run(run_id)
    if not report:
        return None
    intercepts = _intercept_store.get(report.run_id, [])
    patched, _ = apply_patches(intercepts, report.issues, model=report.model, apply=apply)
    after = profile(patched, agent_name=report.agent_name, model=report.model)
    _run_store[after.run_id] = after
    _intercept_store[after.run_id] = patched
    return after
