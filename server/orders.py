# AI in Practice Hub | https://aiinpracticehub.com
"""In-memory copy of the sample orders.

The fixture file is read once when the server starts. This module has no
function that writes the file or changes an order.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_orders() -> dict[str, dict[str, Any]]:
    """Return the sample orders, keyed by order id.

    The JSON file is only read. Each order is copied into a new dict.
    """
    path = Path(__file__).resolve().parents[1] / "fixtures" / "orders.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    return {row["order_id"]: dict(row) for row in rows}
