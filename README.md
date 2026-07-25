# robinhoodmcp

_Making algo-trading deterministic_

Pythonic API wrapper for [Robinhood](https://robinhood.com)'s [MCP trading server](https://robinhood.com/us/en/agentic-trading/). Provides a typed, async-first client for all 52+ trading tools — accounts, orders, portfolio, options, crypto, watchlists, scanners, and more.

This is basically the same as [robinstocks](https://github.com/jmfernandes/robin_stocks), but uses Robinhood's officially provided MCP server as the backend, so it's much less likely to receive breaking changes and less likely to get you restricted for using.

## Installation

```bash
git clone https://github.com/alphillips-lab/robinhoodmcp
cd robinhoodmcp
pip install -e .
```

Requires Python 3.12+.

## Quickstart

### 1. Authenticate via OAuth

```bash
robinhood-login
```

This opens a browser for Robinhood authorization. Tokens are cached to `~/.robinhoodmcp/.tokens/` with automatic refresh — you only need to do this once.

Alternatively, run the script directly:

```bash
python scripts/oauth_login.py
```

### 2. Use the client

```python
from robinhoodmcp import RobinhoodClient

client = RobinhoodClient()

# Sync — all methods have a _sync variant
accounts = client.get_accounts_sync()
portfolio = client.get_portfolio_sync(account_number="123456789")
quotes = client.get_equity_quotes_sync(symbols=["AAPL", "NVDA"])
watchlists = client.get_watchlists_sync()

# Async
import asyncio

async def main():
    async with RobinhoodClient() as client:
        accounts = await client.get_accounts()
        orders = await client.get_equity_orders(account_number="123456789")

asyncio.run(main())
```

## Authentication

### OAuth (default)

No configuration needed. On first use, a browser opens for Robinhood authorization. Tokens are cached to `~/.robinhoodmcp/.tokens/` and refreshed automatically.

```python
client = RobinhoodClient()
```

### Bearer token (fallback)

For headless environments, set `BEARER_TOKEN` in `.env`:

```
BEARER_TOKEN=your_token_here
```

```python
client = RobinhoodClient(bearer_token=os.getenv("BEARER_TOKEN"))
```

### Custom token storage

```python
from pathlib import Path

client = RobinhoodClient(token_storage_path=Path("./custom_tokens"))
```

## CLI Commands

When installed via `pip install -e .`, two commands are available:

| Command | Description |
|---------|-------------|
| `robinhood-list-tools` | List all 52+ available MCP tools with their schemas |
| `robinhood-login` | Trigger OAuth login and cache tokens |

```bash
robinhood-list-tools           # list all tools
robinhood-list-tools --json    # save raw schemas
robinhood-list-tools --token   # force .env bearer token
```

## API Reference

All 52+ Robinhood MCP trading tools are available as typed methods on `RobinhoodClient`. Each has an `async` version and a `_sync` wrapper.

### Accounts & Portfolio

```python
client.get_accounts_sync()
client.get_portfolio_sync(account_number="...")
client.get_realized_pnl_sync(account_number="...")
client.get_pnl_trade_history_sync(account_number="...")
```

### Equities

```python
client.get_equity_quotes_sync(symbols=["AAPL"])
client.get_equity_positions_sync(account_number="...")
client.get_equity_orders_sync(account_number="...")
client.get_equity_fundamentals_sync(symbols=["AAPL"])
client.get_equity_historicals_sync(symbols=["AAPL"], start_time="2024-01-01")
client.get_equity_technical_indicators_sync(symbol="AAPL", interval="1d", start_time="2024-01-01", type_="rsi")
client.get_equity_price_book_sync(symbols=["AAPL"])
client.get_equity_tradability_sync(account_number="...", symbols=["AAPL"])
client.get_equity_tax_lots_sync(account_number="...", symbol="AAPL")
```

### Orders

```python
# Review before placing
client.review_equity_order_sync(
    account_number="...", symbol="AAPL", side="buy",
    type_="limit", quantity="10", limit_price="150.00"
)

# Place
client.place_equity_order_sync(
    account_number="...", symbol="AAPL", side="buy",
    type_="limit", quantity="10", limit_price="150.00",
    ref_id="<UUID>"
)

client.cancel_equity_order_sync(account_number="...", order_id="...")
```

### Options

```python
client.get_option_chains_sync(underlying_symbol="AAPL")
client.get_option_instruments_sync(chain_id="...")
client.get_option_quotes_sync(instrument_ids=["..."])
client.get_option_positions_sync(account_number="...")
client.get_option_orders_sync(account_number="...")

client.review_option_order_sync(account_number="...", legs=[...], quantity="1")
client.place_option_order_sync(account_number="...", legs=[...], quantity="1")
client.cancel_option_order_sync(account_number="...", order_id="...")
```

### Watchlists

```python
client.get_watchlists_sync()
client.get_popular_watchlists_sync()
client.get_watchlist_items_sync(list_id="...")
client.get_option_watchlist_sync()

client.create_watchlist_sync(display_name="Tech Stocks")
client.add_to_watchlist_sync(list_id="...", symbols=["AAPL"])
client.remove_from_watchlist_sync(list_id="...", symbols=["AAPL"])
client.update_watchlist_sync(list_id="...", display_name="New Name")
```

### Search & Scanners

```python
client.search_sync(query="Apple")
client.get_scans_sync()
client.create_scan_sync(title="My Scan", filters=[...])
client.run_scan_sync(scan_id="...")
client.update_scan_filters_sync(scan_id="...", filters=[...])
client.update_scan_config_sync(scan_id="...", sorting_column="Volume", sorting_direction="desc")
```

### Financials & Earnings

```python
client.get_financials_sync(symbols=["AAPL"])
client.get_earnings_calendar_sync()
client.get_earnings_results_sync(symbol="AAPL")
```

### Market Data

```python
client.get_indexes_sync()
client.get_index_quotes_sync(instrument_ids=["..."])
```

See `robinhood-list-tools` for the complete list with parameter schemas.

## Development

```bash
pip install -e ".[dev]"
```

### Scripts

During development, scripts can be run directly without installing the package:

```bash
python scripts/list_tools.py
python scripts/oauth_login.py
python scripts/generate_client.py
```

These support both installed and uninstalled workflows via fallback imports.

### Regenerating the client

When Robinhood adds new MCP tools, regenerate `src/robinhoodmcp/client.py`:

```bash
python scripts/generate_client.py
```

This connects to the MCP server, discovers all available tools, and generates a typed Python client with async + sync methods.

## License
_AI Assisted development_

MIT
