#!/usr/bin/env python3
"""Connect to Robinhood's MCP server and list available tools.

Usage:
    # First, copy .env.example to .env and set your BEARER_TOKEN
    python scripts/list_tools.py
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

MCP_URL = "https://agent.robinhood.com/mcp/trading"

console = Console()


def get_bearer_token() -> str:
    token = os.getenv("BEARER_TOKEN")
    if not token:
        console.print(
            Panel.fit(
                "[bold red]BEARER_TOKEN not found in .env file[/bold red]\n\n"
                "1. Copy .env.example to .env:\n"
                "   [dim]cp .env.example .env[/dim]\n\n"
                "2. Add your Robinhood bearer token:\n"
                "   [dim]BEARER_TOKEN=your_actual_token[/dim]",
                title="Missing Configuration",
            )
        )
        sys.exit(1)
    return token


def format_schema(schema: dict, indent: int = 2) -> str:
    """Format a JSON schema for display, highlighting required fields."""
    if not schema:
        return "None"
    lines = []
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    if not properties:
        return "No parameters"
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
    token = get_bearer_token()

    transport = StreamableHttpTransport(
        url=MCP_URL,
        headers={"Authorization": f"Bearer {token}"},
    )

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

            console.print(
                f"\n[dim]Run with --json to output raw tool definitions.[/dim]"
            )

            if "--json" in sys.argv or "-j" in sys.argv:
                raw = [getattr(t, "model_dump", lambda: {})() for t in tools]
                if not raw or not raw[0]:
                    raw = [str(t) for t in tools]
                output_path = PROJECT_ROOT / "tools_schema.json"
                output_path.write_text(json.dumps(raw, indent=2, default=str))
                console.print(f"[dim]Raw schemas saved to {output_path}[/dim]")

            return 0

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return 1


def main() -> None:
    sys.exit(asyncio.run(list_tools()))


if __name__ == "__main__":
    main()
