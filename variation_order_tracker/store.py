"""Store the variation register as plain JSON, so it can live in version
control next to the code and be read by hand if needed.
"""

from __future__ import annotations

import json
from pathlib import Path

from .model import VariationOrder, parse_date


def load_register(path: str | Path) -> dict:
    """Load a register file. Returns project metadata plus the variations.
    Raises a plain ValueError if the file is missing or malformed."""
    path = Path(path)
    if not path.exists():
        raise ValueError(f"register not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"register is not valid JSON: {path} ({exc})") from None
    if not isinstance(data, dict) or "variations" not in data:
        raise ValueError(f"register is missing the variations list: {path}")
    if "contract_sum" not in data or "original_completion" not in data:
        raise ValueError(
            f"register is missing contract_sum or original_completion: {path}"
        )
    try:
        parse_date(data["original_completion"])
    except ValueError as exc:
        raise ValueError(f"register has a bad original_completion: {exc}") from None
    try:
        contract_sum = float(data["contract_sum"])
    except (TypeError, ValueError):
        raise ValueError("register contract_sum must be a number") from None
    variations = [VariationOrder.from_dict(item) for item in data["variations"]]
    ids = [vo.id for vo in variations]
    if len(ids) != len(set(ids)):
        raise ValueError(f"register has duplicate variation ids: {path}")
    return {
        "project": data.get("project", ""),
        "contract_sum": contract_sum,
        "original_completion": data["original_completion"],
        "variations": variations,
    }


def save_register(path: str | Path, project: str, contract_sum: float,
                  original_completion: str,
                  variations: list[VariationOrder]) -> None:
    """Write the register back to disk, variations in id order."""
    parse_date(original_completion)
    path = Path(path)
    data = {
        "project": project,
        "contract_sum": contract_sum,
        "original_completion": original_completion,
        "variations": [
            vo.to_dict()
            for vo in sorted(variations, key=lambda item: item.id)
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def find_variation(variations: list[VariationOrder],
                   vo_id: str) -> VariationOrder:
    """Find one variation by id, raising a plain error if it is not there."""
    for vo in variations:
        if vo.id == vo_id:
            return vo
    raise ValueError(f"no variation with id {vo_id}")
