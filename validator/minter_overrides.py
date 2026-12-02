# AI in Practice Hub | https://aiinpracticehub.com
"""Import the minter's public signing function.

This module does not open key files. Key material stays inside the minter.
"""

from __future__ import annotations

import sys
from pathlib import Path

_MINTER = Path(__file__).resolve().parents[1] / "minter"
if str(_MINTER) not in sys.path:
    sys.path.insert(0, str(_MINTER))

from mint_token import sign_token

__all__ = ["sign_token"]
