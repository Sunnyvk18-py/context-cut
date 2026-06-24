"""Base patcher interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from contextcut.models.report import LLMIntercept


class BasePatcher(ABC):
    @abstractmethod
    def patch(self, intercepts: list[LLMIntercept]) -> list[LLMIntercept]:
        ...
