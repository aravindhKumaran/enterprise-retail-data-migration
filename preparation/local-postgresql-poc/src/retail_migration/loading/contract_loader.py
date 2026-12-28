"""Load and parse YAML-based table contracts."""

from pathlib import Path
from typing import Any

import yaml


def load_contract(contract_path: Path) -> dict[str, Any]:
    """Load a table contract from a YAML file."""

    if not contract_path.is_file():
        raise FileNotFoundError(
            f"Contract file not found: {contract_path}"
        )

    with contract_path.open("r", encoding="utf-8") as file:
        contract = yaml.safe_load(file)

    if not isinstance(contract, dict) or "table" not in contract:
        raise ValueError(
            f"Invalid contract structure: {contract_path}"
        )

    return contract