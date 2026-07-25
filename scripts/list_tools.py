#!/usr/bin/env python3
"""List available tools on the Robinhood MCP trading server.

Usage:
    python scripts/list_tools.py
    python scripts/list_tools.py --json
    python scripts/list_tools.py --token
"""

import sys
from pathlib import Path

try:
    from robinhoodmcp.cli import main_list_tools
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
    from robinhoodmcp.cli import main_list_tools

if __name__ == "__main__":
    main_list_tools()
