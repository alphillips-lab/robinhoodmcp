"""Robinhood MCP - Pythonic API wrapper for Robinhood's MCP trading server.

Usage:
    # After running scripts/generate_client.py:
    from robinhoodmcp import RobinhoodClient
"""

try:
    from .client import RobinhoodClient
    __all__ = ["RobinhoodClient"]
except ImportError:
    __all__ = []
