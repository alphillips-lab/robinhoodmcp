#!/usr/bin/env python3
"""Trigger Robinhood OAuth login and cache tokens to ~/.robinhoodmcp/.tokens/.

Usage:
    python scripts/oauth_login.py
"""

import sys
from pathlib import Path

try:
    from robinhoodmcp.cli import main_login
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
    from robinhoodmcp.cli import main_login

if __name__ == "__main__":
    main_login()
