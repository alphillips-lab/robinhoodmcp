#!/usr/bin/env python3
"""Connect to Robinhood's MCP server and list available tools.

Authentication:
    By default uses OAuth with auto-discovery — first run opens a browser for
    Robinhood authorization, subsequent runs use cached tokens from
    ~/.robinhoodmcp/.tokens/ with automatic refresh.

    Falls back to BEARER_TOKEN from .env if OAuth is not available.
    Use --token to skip OAuth and force .env token.

Usage:
    python scripts/list_tools.py
    python scripts/list_tools.py --json        # save raw tool schemas
    python scripts/list_tools.py --token        # force .env BEARER_TOKEN
"""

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

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

sys.path.insert(0, str(PROJECT_ROOT / "src"))
from robinhoodmcp.auth import create_oauth, DEFAULT_TOKEN_PATH

MCP_URL = "https://agent.robinhood.com/mcp/trading"

console = Console()


def build_oauth_transport() -> StreamableHttpTransport | None:
    try:
        oauth = create_oauth()
        return StreamableHttpTransport(url=MCP_URL, auth=oauth)
    except Exception as e:
        console.print(f"[dim]OAuth not available: {e}[/dim]")
        return None


def build_bearer_transport() -> StreamableHttpTransport | None:
    token = os.getenv("BEARER_TOKEN")
    if not token:
        return None
    return StreamableHttpTransport(
        url=MCP_URL,
        headers={"Authorization": f"Bearer {token}"},
    )


def build_transport(force_token: bool = False) -> StreamableHttpTransport:
    if not force_token:
        transport = build_oauth_transport()
        if transport is not None:
            console.print(f"[dim]Using OAuth (tokens: {DEFAULT_TOKEN_PATH})[/dim]")
            return transport

    transport = build_bearer_transport()
    if transport is not None:
        console.print("[dim]Using BEARER_TOKEN from .env[/dim]")
        return transport

    console.print(
        Panel.fit(
            "[bold red]No authentication method available[/bold red]\n\n"
            "OAuth:  run [bold]scripts/oauth_login.py[/bold] to set up\n"
            "Token:  copy .env.example to .env and set BEARER_TOKEN\n"
            "        [dim]cp .env.example .env[/dim]",
            title="Missing Authentication",
        )
    )
    sys.exit(1)


def format_schema(schema: dict) -> str:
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


async def list_tools() -> int:
    force_token = "--token" in sys.argv
    transport = build_transport(force_token=force_token)

    console.print(f"[dim]Connecting to {MCP_URL}...[/dim]")

    try:
        async with Client(transport) as client:
            tools_result = await client.list_tools()

            if hasattr(tools_result, "tools"):
                tools = tools_result.tools
            elif isinstance(tools_result, list):
                tools = tools_result
            else:
                console.print("[red]Unexpected result format from list_tools()[/red]")
                console.print(tools_result)
                return 1

            if not tools:
                console.print("[yellow]No tools returned from the server.[/yellow]")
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
                panel_content = f"[bold]Description:[/bold] {desc or 'No description'}\n\n"
                panel_content += "[bold]Parameters:[/bold]\n"
                panel_content += format_schema(schema)

                console.print(Panel(panel_content, title=title, expand=False))

            if "--json" in sys.argv or "-j" in sys.argv:
                raw = [getattr(t, "model_dump", lambda: {})() for t in tools]
                if not raw or not raw[0]:
                    raw = [str(t) for t in tools]
                output_path = PROJECT_ROOT / "tools_schema.json"
                output_path.write_text(json.dumps(raw, indent=2, default=str))
                console.print(f"[dim]Raw schemas saved to {output_path}[/dim]")

            console.print(
                f"\n[dim]Run 'scripts/generate_client.py' to regenerate the client.[/dim]"
            )

            return 0

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return 1


def main() -> None:
    sys.exit(asyncio.run(list_tools()))


if __name__ == "__main__":
    main()
