from __future__ import annotations

from typing import Literal

Variant = Literal["neutral", "primary", "success", "warning", "error", "info"]

VARIANTS: tuple[Variant, ...] = (
    "neutral",
    "primary",
    "success",
    "warning",
    "error",
    "info",
)

STATUS_VARIANTS: dict[str, Variant] = {
    "ok": "success",
    "pass": "success",
    "passed": "success",
    "success": "success",
    "done": "success",
    "healthy": "success",
    "warn": "warning",
    "warning": "warning",
    "degraded": "warning",
    "late": "warning",
    "error": "error",
    "failed": "error",
    "fail": "error",
    "critical": "error",
    "down": "error",
    "running": "info",
    "run": "info",
    "pending": "neutral",
    "todo": "neutral",
    "info": "info",
    "skip": "neutral",
    "skipped": "neutral",
}

STATUS_LABELS: dict[str, str] = {
    "ok": "OK",
    "pass": "OK",
    "passed": "OK",
    "success": "OK",
    "done": "DONE",
    "healthy": "OK",
    "warn": "WARNING",
    "warning": "WARNING",
    "degraded": "WARNING",
    "late": "WARNING",
    "error": "ERROR",
    "failed": "ERROR",
    "fail": "ERROR",
    "critical": "ERROR",
    "down": "ERROR",
    "running": "RUNNING",
    "run": "RUNNING",
    "pending": "PENDING",
    "todo": "PENDING",
    "info": "INFO",
    "skip": "SKIPPED",
    "skipped": "SKIPPED",
}


def variant_for_status(value: object) -> Variant | None:
    return STATUS_VARIANTS.get(str(value).strip().lower())


def label_for_status(value: object) -> str:
    text = str(value)
    return STATUS_LABELS.get(text.strip().lower(), text)
