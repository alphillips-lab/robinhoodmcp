"""Command-line interface for Robinhood MCP client."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

from .auth import create_oauth, DEFAULT_TOKEN_PATH
from .client import RobinhoodClient

load_dotenv()

MCP_URL = "https://agent.robinhood.com/mcp/trading"
console = Console()


# ---------------------------------------------------------------------------
# list-tools
# ---------------------------------------------------------------------------


def _build_oauth_transport() -> StreamableHttpTransport | None:
    try:
        oauth = create_oauth()
        return StreamableHttpTransport(url=MCP_URL, auth=oauth)
    except Exception as e:
        console.print(f"[dim]OAuth not available: {e}[/dim]")
        return None


def _build_bearer_transport() -> StreamableHttpTransport | None:
    token = os.getenv("BEARER_TOKEN")
    if not token:
        return None
    return StreamableHttpTransport(
        url=MCP_URL,
        headers={"Authorization": f"Bearer {token}"},
    )


def _build_transport(force_token: bool = False) -> StreamableHttpTransport:
    if not force_token:
        transport = _build_oauth_transport()
        if transport is not None:
            console.print(f"[dim]Using OAuth (tokens: {DEFAULT_TOKEN_PATH})[/dim]")
            return transport

    transport = _build_bearer_transport()
    if transport is not None:
        console.print("[dim]Using BEARER_TOKEN from .env[/dim]")
        return transport

    console.print(
        Panel.fit(
            "[bold red]No authentication method available[/bold red]\n\n"
            "OAuth:  run [bold]robinhood-login[/bold] to set up\n"
            "Token:  set BEARER_TOKEN in .env",
            title="Missing Authentication",
        )
    )
    sys.exit(1)


def _format_schema(schema: dict) -> str:
    if not schema:
        return "None"
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    if not properties:
        return "No parameters"
    lines = []
    for name, prop in properties.items():
        req_marker = " [bold red]*[/bold red]" if name in required else ""
        prop_type = prop.get("type", "any")
        desc = prop.get("description", "")
        if "enum" in prop:
            prop_type = f"{prop_type} enum: {prop['enum']}"
        lines.append(f"  {name}: {prop_type}{req_marker}")
        if desc:
            lines.append(f"    [dim]{desc}[/dim]")
    return "\n".join(lines)


async def _list_tools() -> int:
    force_token = "--token" in sys.argv
    transport = _build_transport(force_token=force_token)

    console.print(f"[dim]Connecting to {MCP_URL}...[/dim]")

    try:
        async with Client(transport) as client:
            tools_result = await client.list_tools()

            if hasattr(tools_result, "tools"):
                tools = tools_result.tools
            elif isinstance(tools_result, list):
                tools = tools_result
            else:
                console.print("[red]Unexpected result format[/red]")
                return 1

            if not tools:
                console.print("[yellow]No tools returned.[/yellow]")
                return 0

            console.print(
                f"\n[bold green]Found {len(tools)} tools[/bold green] "
                f"on Robinhood MCP server:\n"
            )

            for i, tool in enumerate(tools, 1):
                name = getattr(tool, "name", str(tool))
                desc = getattr(tool, "description", "")
                schema = getattr(tool, "inputSchema", None) or {}

                title = Text(f"{i}. {name}", style="bold cyan")
                body = f"[bold]Description:[/bold] {desc or 'No description'}\n\n"
                body += "[bold]Parameters:[/bold]\n"
                body += _format_schema(schema)

                console.print(Panel(body, title=title, expand=False))

            if "--json" in sys.argv or "-j" in sys.argv:
                raw = [getattr(t, "model_dump", lambda: {})() for t in tools]
                if not raw or not raw[0]:
                    raw = [str(t) for t in tools]
                out = Path.cwd() / "tools_schema.json"
                out.write_text(json.dumps(raw, indent=2, default=str))
                console.print(f"[dim]Raw schemas saved to {out}[/dim]")

            console.print("[dim]Run 'robinhood-generate-client' to regenerate the client.[/dim]")
            return 0

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return 1


def main_list_tools() -> None:
    sys.exit(asyncio.run(_list_tools()))


# ---------------------------------------------------------------------------
# login
# ---------------------------------------------------------------------------


async def _login() -> int:
    console.print(
        "[bold]Robinhood MCP OAuth Login[/bold]\n"
        f"[dim]Tokens will be cached to {DEFAULT_TOKEN_PATH}[/dim]\n"
    )

    client = RobinhoodClient()

    try:
        async with client:
            result = await client.get_accounts()
            accounts = result.get("data", {}).get("accounts", [])
            labels = [
                f"  • {a.get('account_number', '?')} ({a.get('type', '?')})"
                for a in accounts
            ]
            console.print(
                f"\n[bold green]Authenticated![/bold green] "
                f"Found {len(accounts)} account(s):"
            )
            for label in labels:
                console.print(label)
            console.print(f"\n[dim]Tokens cached to {DEFAULT_TOKEN_PATH}[/dim]")
            return 0
    except Exception as e:
        console.print(f"\n[bold red]Login failed:[/bold red] {e}")
        return 1
        return 1


def main_login() -> None:
    sys.exit(asyncio.run(_login()))
