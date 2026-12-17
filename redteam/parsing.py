"""Pull one JSON object out of a model reply. Used by the optional fuzzy judge."""

from __future__ import annotations

import json
import re


class ModelOutputError(ValueError):
    """The model reply did not contain a JSON object."""


def extract_json_object(text: str) -> dict:
    """Accept raw JSON or a fenced block. Extra prose around the object is ignored."""
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?", "", stripped, count=1).strip()
        stripped = re.sub(r"```$", "", stripped).strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end <= start:
        raise ModelOutputError("no JSON object in model output")
    try:
        payload = json.loads(stripped[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ModelOutputError("invalid JSON object") from exc
    if not isinstance(payload, dict):
        raise ModelOutputError("JSON value was not an object")
    return payload
