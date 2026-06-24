"""Load mock procurement datasets from the project root mock_data directory."""

from __future__ import annotations

import json
from pathlib import Path


def _project_root() -> Path:
    """Return the project root directory for this repository."""
    return Path(__file__).resolve().parent.parent


def load_budgets() -> list[dict[str, object]]:
    """Load and return budget records from mock_data/budgets.json."""
    file_path = _project_root() / "mock_data" / "budgets.json"
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_vendors() -> list[dict[str, object]]:
    """Load and return vendor records from mock_data/vendors.json."""
    file_path = _project_root() / "mock_data" / "vendors.json"
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_policies() -> list[dict[str, object]]:
    """Load and return policy records from mock_data/policies.json."""
    file_path = _project_root() / "mock_data" / "policies.json"
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_requests() -> list[dict[str, object]]:
    """Load and return sample purchase requests from mock_data/requests.json."""
    file_path = _project_root() / "mock_data" / "requests.json"
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)
