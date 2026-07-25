#!/usr/bin/env python3
"""Trigger Robinhood OAuth login and cache tokens.

On first run this opens a browser for Robinhood authorization and caches
the resulting tokens to ~/.robinhoodmcp/.tokens/.  Subsequent runs use
the cached tokens with automatic refresh — no re-authorization needed.

Usage:
    python scripts/oauth_login.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from robinhoodmcp import RobinhoodClient, DEFAULT_TOKEN_PATH
from rich.console import Console

console = Console()


async def main() -> int:
    console.print(
        "[bold]Robinhood MCP OAuth Login[/bold]\n"
        f"[dim]Tokens will be cached to {DEFAULT_TOKEN_PATH}[/dim]\n"
    )

    client = RobinhoodClient()

    try:
        async with client:
            result = await client.get_accounts()
            accounts = result.get("data", {}).get("accounts", [])
            labels = [f"  • {a.get('account_number', '?')} ({a.get('type', '?')})" for a in accounts]
            console.print(f"\n[bold green]Authenticated![/bold green] Found {len(accounts)} account(s):")
            for label in labels:
                console.print(label)
            console.print(f"\n[dim]Tokens cached to {DEFAULT_TOKEN_PATH}[/dim]")
            return 0
    except Exception as e:
        console.print(f"\n[bold red]Login failed:[/bold red] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
