"""Robinhood MCP - Pythonic API wrapper for Robinhood's MCP trading server.

Usage:
    from robinhoodmcp import RobinhoodClient

    # OAuth (default) — first run opens browser for authorization,
    # tokens cached to ~/.robinhoodmcp/.tokens/
    client = RobinhoodClient()

    # Manual bearer token
    client = RobinhoodClient(bearer_token="...")
"""

from .auth import create_oauth, DEFAULT_TOKEN_PATH

try:
    from .client import RobinhoodClient
    __all__ = ["RobinhoodClient", "create_oauth", "DEFAULT_TOKEN_PATH"]
except ImportError:
    __all__ = ["create_oauth", "DEFAULT_TOKEN_PATH"]
