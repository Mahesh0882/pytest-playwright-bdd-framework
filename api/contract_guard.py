"""Contract drift guard for API responses."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _infer_schema(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {
            "type": "object",
            "properties": {k: _infer_schema(v) for k, v in value.items()},
            "required": sorted(list(value.keys())),
        }
    if isinstance(value, list):
        item_schema = _infer_schema(value[0]) if value else {"type": "null"}
        return {"type": "array", "items": item_schema}
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, int):
        return {"type": "integer"}
    if isinstance(value, float):
        return {"type": "number"}
    if value is None:
        return {"type": "null"}
    return {"type": "string"}


def check_contract_drift(
    endpoint_key: str,
    payload: Any,
    contracts_dir: Path,
    mode: str = "check",
) -> dict[str, Any]:
    """
    Compare inferred schema against baseline contract.

    mode=check -> fail on drift
    mode=update -> refresh baseline schema
    """
    contracts_dir.mkdir(parents=True, exist_ok=True)
    schema_path = contracts_dir / f"{endpoint_key}.schema.json"
    inferred = _infer_schema(payload)

    if mode == "update" or not schema_path.exists():
        schema_path.write_text(json.dumps(inferred, indent=2), encoding="utf-8")
        return {"endpoint_key": endpoint_key, "drift": False, "updated": True, "schema_path": schema_path.as_posix()}

    baseline = json.loads(schema_path.read_text(encoding="utf-8"))
    drift = baseline != inferred
    if drift and mode == "check":
        raise AssertionError(
            f"API contract drift detected for '{endpoint_key}'. "
            f"Run with CONTRACT_MODE=update to refresh baseline: {schema_path.as_posix()}"
        )
    return {"endpoint_key": endpoint_key, "drift": drift, "updated": False, "schema_path": schema_path.as_posix()}
