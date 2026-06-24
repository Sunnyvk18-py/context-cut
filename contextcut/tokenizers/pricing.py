"""Model pricing registry."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

MODEL_PRICING: dict[str, tuple[float, float]] = {
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4-turbo": (10.00, 30.00),
    "o3": (10.00, 40.00),
    "o4-mini": (1.10, 4.40),
    "claude-opus-4-6": (15.00, 75.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-haiku-4-5": (0.80, 4.00),
    "deepseek-chat": (0.27, 1.10),
    "deepseek-v4-flash": (0.14, 0.28),
    "llama-3.1-8b": (0.18, 0.18),
    "gemini-2.0-flash": (0.075, 0.30),
    "mock": (2.50, 10.00),
}

DEFAULT_MODEL = "gpt-4o"


def _normalize(model: str) -> str:
    m = model.lower().strip()
    for key in MODEL_PRICING:
        if key in m or m.startswith(key.split("-")[0]):
            return key
    return m


def compute_cost(input_tokens: int, output_tokens: int, model: str) -> float:
    normalized = _normalize(model)
    if normalized not in MODEL_PRICING:
        logger.warning("Unknown model %s — using gpt-4o pricing", model)
        normalized = DEFAULT_MODEL
    input_rate, output_rate = MODEL_PRICING[normalized]
    return (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000
