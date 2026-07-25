#!/usr/bin/env python3
"""Discover MCP tools from Robinhood's server and generate a typed Python client.

Usage:
    # First verify auth works with list_tools.py
    python scripts/list_tools.py

    # Then generate the client:
    python scripts/generate_client.py

    # This produces src/robinhoodmcp/client.py
"""

import asyncio
import os
import sys
import textwrap
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "src" / "robinhoodmcp" / "client.py"

load_dotenv(PROJECT_ROOT / ".env")

MCP_URL = "https://agent.robinhood.com/mcp/trading"

console = Console()

JSONSCHEMA_TO_PYTHON = {
    "string": "str",
    "integer": "int",
    "number": "float",
    "boolean": "bool",
    "array": "list",
    "object": "dict",
    "null": "None",
}

RESERVED_WORDS = {
    "async", "await", "import", "from", "class", "def", "return",
    "if", "else", "elif", "for", "while", "try", "except", "finally",
    "with", "as", "pass", "raise", "yield", "lambda", "global", "nonlocal",
    "True", "False", "None", "and", "or", "not", "in", "is", "del",
    "type", "id", "object", "list", "dict", "set", "str", "int", "float",
    "bool", "bytes", "tuple", "range", "print", "input", "open", "file",
    "self", "cls", "args", "kwargs",
}


def safe_param_name(name: str) -> str:
    """Make a safe Python parameter name."""
    name = name.replace("-", "_").replace(".", "_").replace(" ", "_")
    if name in RESERVED_WORDS:
        name = f"{name}_"
    return name


def json_type_to_python(prop: dict) -> str:
    """Convert a JSON Schema property to a Python type annotation."""
    json_type = prop.get("type", "Any")

    if "anyOf" in prop:
        types = []
        for opt in prop["anyOf"]:
            t = opt.get("type", "Any")
            types.append(JSONSCHEMA_TO_PYTHON.get(t, "Any"))
        return " | ".join(sorted(set(types)))

    if isinstance(json_type, list):
        types = [JSONSCHEMA_TO_PYTHON.get(t, "Any") for t in json_type]
        return " | ".join(sorted(set(types)))

    return JSONSCHEMA_TO_PYTHON.get(json_type, "Any")


def build_method_signature(tool_name: str, input_schema: dict) -> tuple[str, str, str]:
    """Build typed method signature parameters, docstring, and call.

    Returns (params_str, docstring_lines, call_kwargs_str)
    """
    safe_name = safe_param_name(tool_name)
    properties = input_schema.get("properties", {})
    required = set(input_schema.get("required", []))

    params = []
    call_kwargs = []
    doc_lines = []

    sorted_props = sorted(properties.items(), key=lambda kv: (kv[0] not in required, kv[0]))

    for prop_name, prop_def in sorted_props:
        py_name = safe_param_name(prop_name)
        py_type = json_type_to_python(prop_def)
        desc = prop_def.get("description", "")

        if prop_name in required:
            params.append(f"{py_name}: {py_type}")
        else:
            params.append(f"{py_name}: {py_type} | None = None")

        call_kwargs.append(f'"{prop_name}": {py_name}')
        if desc:
            doc_lines.append(f"        {py_name}: {desc}")

    params_str = "self, " + ", ".join(params) if params else "self"
    call_str = f"{{{', '.join(call_kwargs)}}}" if call_kwargs else "{}"

    return params_str, "\n".join(doc_lines), call_str


def generate_client(tools: list) -> str:
    """Generate the complete client.py file content from a list of MCP tools."""
    methods = []
    sync_wrappers = []

    for tool in tools:
        name = tool.name if hasattr(tool, "name") else tool.get("name", "")
        description = tool.description if hasattr(tool, "description") else tool.get("description", "")
        input_schema = tool.inputSchema if hasattr(tool, "inputSchema") else tool.get("inputSchema", {})

        if isinstance(input_schema, dict) and not input_schema:
            input_schema = {}

        safe_name = safe_param_name(name)
        params_str, param_docs, call_str = build_method_signature(name, input_schema)

        clean_desc = (description or "No description provided.").replace("\n", "\n        ")
        desc_line = f'        """{clean_desc}"""'
        if param_docs:
            desc_line = (
                f'        """{clean_desc}\n\n'
                f"        Args:\n{param_docs}\n"
                f'        """'
            )

        async_body = f"""\
    async def {safe_name}({params_str}) -> dict:
{desc_line}
        return await self._call_tool("{name}", {call_str})
"""
        async_method = textwrap.indent(textwrap.dedent(async_body), "    ")

        sync_body = f"""\
    def {safe_name}_sync({params_str}) -> dict:
{desc_line}
        import asyncio
        async def _call():
            async with self as client:
                return await client.{safe_name}({", ".join(p.split(":")[0].strip() for p in params_str.split(", ")[1:]) if params_str != "self" else ""})
        return asyncio.run(_call())
"""
        sync_method = textwrap.indent(textwrap.dedent(sync_body), "    ")

        methods.append(async_method)
        sync_wrappers.append(sync_method)

    methods_text = "\n\n".join(m.rstrip() for m in methods)
    sync_text = "\n\n".join(m.rstrip() for m in sync_wrappers)

    template = f'''"""Auto-generated client for Robinhood MCP trading server.

Generated by scripts/generate_client.py — do not edit by hand.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from fastmcp import Client
from fastmcp.client.auth import OAuth
from fastmcp.client.transports import StreamableHttpTransport

from .auth import create_oauth

MCP_URL = "https://agent.robinhood.com/mcp/trading"


class RobinhoodClient:
    """Typed Python API for Robinhood's MCP trading server.

    Each method maps to an MCP tool call. Methods are async by default;
    synchronous wrappers are available with the ``_sync`` suffix.

    Supports two authentication modes:

    - **OAuth (default)**: Opens a browser for Robinhood authorization on
      first use, caches tokens to ``~/.robinhoodmcp/.tokens/``, and
      auto-refreshes expired tokens. No configuration needed::

          client = RobinhoodClient()
          accounts = client.get_accounts_sync()

    - **Manual bearer token**: Pass a pre-generated token (e.g. from an
      env var).  Useful for headless environments::

          client = RobinhoodClient(bearer_token="...")

    A custom token storage path can be set via ``token_storage_path``.
    """

    def __init__(
        self,
        *,
        bearer_token: str | None = None,
        token_storage_path: Path | None = None,
    ) -> None:
        self._token = bearer_token
        self._token_storage_path = token_storage_path
        self._client: Client | None = None
        self._oauth: OAuth | None = None

    def _build_transport(self) -> StreamableHttpTransport:
        kwargs = {{"url": MCP_URL}}
        if self._token:
            kwargs["headers"] = {{"Authorization": f"Bearer {{self._token}}"}}
        else:
            if self._oauth is None:
                self._oauth = create_oauth(self._token_storage_path)
            kwargs["auth"] = self._oauth
        return StreamableHttpTransport(**kwargs)

    async def __aenter__(self) -> "RobinhoodClient":
        self._client = Client(self._build_transport())
        await self._client.__aenter__()
        return self

    async def __aexit__(self, *args: Any) -> None:
        if self._client:
            await self._client.__aexit__(*args)
            self._client = None

    async def _call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        if self._client is None:
            transport = self._build_transport()
            self._client = Client(transport)
            await self._client.__aenter__()
        filtered = {{k: v for k, v in (arguments or {{}}).items() if v is not None}}
        result = await self._client.call_tool(name, arguments=filtered)
        if result.is_error:
            text = ""
            if result.content:
                text = getattr(result.content[0], "text", str(result.content[0]))
            raise RuntimeError(f"MCP tool '{{name}}' error: {{text}}")
        text = result.content[0].text if result.content else ""
        return json.loads(text) if text else {{}}

    async def close(self) -> None:
        if self._client:
            await self._client.__aexit__(None, None, None)
            self._client = None

{methods_text}

    # ------------------------------------------------------------------
    # Synchronous wrappers
    # ------------------------------------------------------------------

{sync_text}
'''

    return template


async def main() -> int:
    transport = None

    # Try OAuth first
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    try:
        from robinhoodmcp.auth import create_oauth
        oauth = create_oauth()
        transport = StreamableHttpTransport(url=MCP_URL, auth=oauth)
        console.print("[dim]Using OAuth[/dim]")
    except Exception:
        pass

    # Fall back to bearer token
    if transport is None:
        token = os.getenv("BEARER_TOKEN")
        if not token:
            console.print(
                "[bold red]No authentication available[/bold red]\n"
                "  OAuth:  run [bold]scripts/oauth_login.py[/bold] first\n"
                "  Token:  set BEARER_TOKEN in .env"
            )
            return 1
        transport = StreamableHttpTransport(
            url=MCP_URL,
            headers={"Authorization": f"Bearer {token}"},
        )
        console.print("[dim]Using BEARER_TOKEN from .env[/dim]")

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
                return 1

            console.print(f"[green]Discovered {len(tools)} tools.[/green]")

            code = generate_client(tools)
            OUTPUT_PATH.write_text(code)
            console.print(f"[bold green]Generated {OUTPUT_PATH}[/bold green]")

            tool_names = [getattr(t, "name", "?") for t in tools]
            console.print(Panel("\n".join(f"  - {n}" for n in tool_names),
                                title="Generated Methods"))

            return 0

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
