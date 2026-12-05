"""Input validation helpers for deterministic algorithm simulators."""

from __future__ import annotations

from typing import Any

from app.core.errors import ValidationAppError


def validate_int_list(
    raw: Any,
    *,
    field: str = "array",
    min_len: int = 0,
    max_len: int = 64,
    require_sorted: bool = False,
) -> list[int]:
    if not isinstance(raw, list):
        raise ValidationAppError(
            "Invalid simulator input.",
            [{"field": field, "issue": f"'{field}' must be a list of integers."}],
        )
    if len(raw) < min_len or len(raw) > max_len:
        raise ValidationAppError(
            "Invalid simulator input.",
            [{"field": field, "issue": f"'{field}' length must be between {min_len} and {max_len}."}],
        )
    out: list[int] = []
    for i, item in enumerate(raw):
        if isinstance(item, bool) or not isinstance(item, int):
            raise ValidationAppError(
                "Invalid simulator input.",
                [{"field": f"{field}[{i}]", "issue": "All array elements must be integers."}],
            )
        if item < -10_000_000 or item > 10_000_000:
            raise ValidationAppError(
                "Invalid simulator input.",
                [{"field": f"{field}[{i}]", "issue": "Integer out of supported range [-10^7, 10^7]."}],
            )
        out.append(item)

    if require_sorted:
        for i in range(1, len(out)):
            if out[i] < out[i - 1]:
                raise ValidationAppError(
                    "Binary Search / sorted algorithm requires an ascending sorted array.",
                    [{"field": field, "issue": f"Array is not sorted ascending at index {i} ({out[i - 1]} > {out[i]})."}],
                )
    return out


def validate_int(raw: Any, *, field: str, minimum: int = -10_000_000, maximum: int = 10_000_000) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValidationAppError(
            "Invalid simulator input.",
            [{"field": field, "issue": f"'{field}' must be an integer."}],
        )
    if raw < minimum or raw > maximum:
        raise ValidationAppError(
            "Invalid simulator input.",
            [{"field": field, "issue": f"'{field}' must be between {minimum} and {maximum}."}],
        )
    return raw
