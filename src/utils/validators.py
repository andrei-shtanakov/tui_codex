"""Validation helpers used across the application."""

from __future__ import annotations

from typing import Dict, Iterable, Optional


class ValidationError(ValueError):
    """Raised when provided data fails validation checks."""


DEFAULT_TEMPERATURE_MIN = 0.0
DEFAULT_TEMPERATURE_MAX = 2.0


def validate_agent_name(name: str) -> str:
    """Ensure the agent name is non-empty and trimmed."""

    normalized = name.strip()
    if not normalized:
        raise ValidationError("Agent name must not be empty.")
    return normalized


def validate_system_message(message: str) -> str:
    """Ensure the system message is non-empty and trimmed."""

    normalized = message.strip()
    if not normalized:
        raise ValidationError("System message must not be empty.")
    return normalized


def validate_model(model: str, *, available_models: Optional[Iterable[str]] = None) -> str:
    """Ensure the provided model identifier is valid."""

    normalized = model.strip()
    if not normalized:
        raise ValidationError("Model selection is required.")
    if available_models is not None and normalized not in available_models:
        raise ValidationError(f"Model '{normalized}' is not available.")
    return normalized


def validate_temperature(temperature: float) -> float:
    """Ensure the temperature stays within the supported range."""

    if temperature < DEFAULT_TEMPERATURE_MIN or temperature > DEFAULT_TEMPERATURE_MAX:
        raise ValidationError(
            "Temperature must be between "
            f"{DEFAULT_TEMPERATURE_MIN} and {DEFAULT_TEMPERATURE_MAX}."
        )
    return float(temperature)


def validate_max_tokens(max_tokens: Optional[int]) -> Optional[int]:
    """Ensure the max token limit is positive when provided."""

    if max_tokens is None:
        return None
    if max_tokens <= 0:
        raise ValidationError("Max tokens must be a positive integer when provided.")
    return int(max_tokens)


def validate_agent_config(
    *,
    name: str,
    system_message: str,
    model: str,
    temperature: float,
    max_tokens: Optional[int],
    streaming: bool,
    tools_enabled: bool,
    available_models: Optional[Iterable[str]] = None,
) -> Dict[str, object]:
    """Validate and normalise agent configuration payloads."""

    return {
        "name": validate_agent_name(name),
        "system_message": validate_system_message(system_message),
        "model": validate_model(model, available_models=available_models),
        "temperature": validate_temperature(temperature),
        "max_tokens": validate_max_tokens(max_tokens),
        "streaming": bool(streaming),
        "tools_enabled": bool(tools_enabled),
    }


__all__ = [
    "ValidationError",
    "validate_agent_config",
    "validate_agent_name",
    "validate_system_message",
    "validate_model",
    "validate_temperature",
    "validate_max_tokens",
]


