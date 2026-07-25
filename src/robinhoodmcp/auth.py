"""OAuth authentication helpers for the Robinhood MCP client."""

from __future__ import annotations

from pathlib import Path

from key_value.aio.stores.filetree import FileTreeStore
from key_value.aio.stores.filetree.store import (
    FileTreeV1CollectionSanitizationStrategy,
    FileTreeV1KeySanitizationStrategy,
)
from fastmcp.client.auth import OAuth

MCP_URL = "https://agent.robinhood.com/mcp/trading"
DEFAULT_TOKEN_PATH = Path.home() / ".robinhoodmcp" / ".tokens"


def create_oauth(storage_path: Path | None = None) -> OAuth:
    path = storage_path or DEFAULT_TOKEN_PATH
    path.mkdir(parents=True, exist_ok=True)
    store = FileTreeStore(
        data_directory=str(path),
        key_sanitization_strategy=FileTreeV1KeySanitizationStrategy(directory=path),
        collection_sanitization_strategy=FileTreeV1CollectionSanitizationStrategy(directory=path),
    )
    return OAuth(
        mcp_url=MCP_URL,
        token_storage=store,
        client_name="RobinhoodMCP",
    )
