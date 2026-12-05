# Change log

All notable changes to **bdshare** are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---
## [Unreleased]

## [1.3.1] - 2026-12-05

### Fixed
- The `BDShare` client's response cache never stored anything: an empty cache counted as false, so every `use_cache=True` call fetched again. Results are now cached, and a cached pandas result is returned without the `ValueError` its truth value would have raised.

### Changed
- CI runs the offline tests only (`BDSHARE_SKIP_LIVE=1`) on Python 3.9, 3.11, 3.12 and 3.13; live DSE tests run when the workflow is started by hand. Every test that calls DSE now honours `BDSHARE_SKIP_LIVE`. PyPy is no longer tested: bdshare never declared support for it, and lxml and pandas don't build or import reliably there.
- The README states the real minimum, Python 3.9 (it said 3.7).

## [1.3.0] - 2026-12-05

### Added
- `fetched_at(result)`: when the data in a result was fetched, as a UTC `datetime`. Every public data function stamps its pandas results (`df.attrs["fetched_at"]`, plus the URLs in `df.attrs["sources"]`) with the time of the earliest response they were built from, including fetches made in parallel. It's the time bdshare received the data, not when DSE produced it. Polars results and plain values carry no time.
- `BDShareAccessDenied`, a subclass of `BDShareError`, raised when a site answers HTTP 401, 403 or 451. It carries `status`, `url` and the start of the response `body`, so callers can tell a refusal (for example dse.com.bd's "automated access to this site is not permitted") from a network fault or an outage. Existing `except BDShareError` handlers still catch it.

### Changed
- A 401, 403 or 451 response is no longer retried. Before, every refusal was requested three times with back-off and then reported as `Last error: None`. The `HTTP 403 from ...` warning is still logged once, so log-based block detectors keep working.
- With `BDSHARE_SOURCE=auto`, a refusal from dsebd.org still falls back to the legacy site, as any other dsebd.org failure does.

## [1.2.10] - 2026-11-20

### Changed
- With `BDSHARE_SOURCE=auto` (the default), an **empty** answer from dsebd.org now falls back to the legacy site, the same as a failed one. Before, only errors triggered the fallback, so data that dsebd.org doesn't have but old.dsebd.org does (older dates, some instruments and news) came back as "No ... data found." If the legacy site has nothing either, the result is still empty and callers raise the same "No ... data found." error as before. `BDSHARE_SOURCE=new` still never consults the legacy site.
- `get_historical_data()`, `get_basic_historical_data()` and `get_close_price_data()` fill in the older part of a range from the legacy site when dsebd.org's rows start more than 12 days after `start`. Before, such a range came back silently cut short. A shorter gap (a weekend or holiday at the start of the range) doesn't trigger a legacy request. Rows keep their existing date order, and a day present on both sites keeps dsebd.org's figures.

## [1.2.9] - 2026-11-05

### Added
- `get_today_news()`: today's DSE news.
- `get_news_archive_7days()`: DSE news from the last 7 days.
- `get_news(news_type='today')` and `get_news(news_type='archive7d')`, which also work through `BDShare.get_news()`.

Both functions read the current site's news API first and fall back to the legacy site's `ajax/load-news.php` feed, following `BDSHARE_SOURCE` like the other data functions.

### Changed
- `safe_get()` and `safe_post()` take an optional `headers` parameter. The legacy news feed only returns content for requests with an `X-Requested-With: XMLHttpRequest` header and a matching `Referer`.

## [1.2.8] - 2026-10-09

### Added
- `get_dividend_declarations(start?, end?, code?)` (and `BDShare.get_dividend_declarations()`, `get_news(news_type='dividend')`, plus a `dividend_declarations` MCP tool): dividend declarations with year end, dividend, AGM date, time, venue and record date, read from the "Dividend Declaration" items in the current site's news feed. Defaults to the last 180 days. Fields an announcement leaves out are `None`.
- `get_company_details(symbol)` (and `BDShare.get_company_details()`, plus a `company_details` MCP tool): a company's details from the current DSE site, as a dict. It includes profile and contact fields, capital, market data, AGM date and year end, with DataFrames for the shareholding pattern, dividend history, multi-year and interim financials, P/E trend and recent announcements. Fields DSE has no data for are left out, so read optional ones with `.get()`. `get_company_info()` still returns the legacy site's tables.

### Changed
- `get_last_trade_price_data()` now reads the current site's price feed first and falls back to the legacy `quotes.txt`, like the other data functions. Both give the same figures.
- `DSE_URL` in `bdshare/util/vars.py` now points to `https://dse.com.bd/` (was `https://dsebd.org/`).
- Faster all-instrument history from dsebd.org: `get_historical_data()`, `get_basic_historical_data()` and `get_close_price_data()` now page through the day-end archive (500 rows per page, pages fetched in parallel) instead of fetching every instrument past the row cap one at a time. A month of all instruments drops from about 90s and ~200 requests to about 10s and ~28 requests. Rows within a date now come back in symbol order.
- Legacy-site HTML is parsed with lxml directly instead of BeautifulSoup, which cuts parse time about 5–10x (for example, the latest-share-price page from ~250ms to ~40ms of CPU). `get_company_info()` converts only the data tables after the page's ~400 layout tables, which brings parsing from ~0.6s to ~0.03s.
- Date ranges that dsebd.org truncates (news, extended market info) are split and re-fetched in parallel rather than one half at a time.
- The shared HTTP session keeps up to 8 connections per host open, so parallel requests reuse connections.
- `get_price_sensitive_news()` works only on dsebd.org. The legacy news archive does not mark price-sensitive items, so with `BDSHARE_SOURCE=legacy` it now raises `BDShareError` saying so, instead of "No price-sensitive news found."

### Deprecated
These read only the legacy site. Each still works, and now emits a `DeprecationWarning` naming its replacement. They will be removed in 2.0.0.
- `get_agm_news()` → `get_dividend_declarations()`. The legacy AGM page has not been updated since 2020, so it returns six-year-old data.
- `get_news(news_type='agm')` → `get_news(news_type='dividend')`.
- `get_company_info()` → `get_company_details()`. The returned shape differs: a dict with DataFrames for the tabular parts, not the legacy page's list of tables.
- `get_company_inf()` (already deprecated) now points to `get_company_details()`.
- `BDShare.get_company_profile()` → `BDShare.get_company_details()`.
- The `agm_news` and `company_info` MCP tools → `dividend_declarations` and `company_details`. Their descriptions say so; MCP tools have no warning mechanism.

### Fixed
- `get_last_trade_price_data()` returned a single garbled column whose header was the first instrument's row (e.g. `1JANATAMF \t 3.4`). It now returns `symbol` and `ltp` columns with one row per instrument.
- On the legacy site, `get_all_news()` returned no rows unless called with a symbol. With no arguments it now reads the latest-news feed, and with a date range it sends both dates (filling in a missing one), which the archive needs. Dates passed with a symbol are now applied as a filter, as on dsebd.org.

### Removed
- `DSE_ALT_URL` and `DSE_LEGACY_ALT_URL` from `bdshare/util/vars.py`. Requests now go only to `DSE_URL` (`https://dse.com.bd/`) and `DSE_LEGACY_URL` (`https://old.dsebd.org/`), with no alternate host tried within an attempt.

## [1.2.7] - 2026-09-25

### Added
- Support for the redesigned **dsebd.org** site. The new site no longer serves the legacy `.php` pages (they return 404) and loads its data from a JSON API instead. Every data function now tries the dsebd.org API first and falls back to the legacy site (old.dsebd.org) if that fails, returning the same columns either way: current trade data, trading codes, DSEX data, historical/basic historical/close price data, market status, market info (and extended market info), latest P/E, market depth, top gainers, top twenty shares, and news (all, corporate, price-sensitive).
- `BDSHARE_SOURCE` environment variable (or `bdshare.util.vars.DSE_SOURCE` at runtime) to choose the site: `auto` (default: dsebd.org, then legacy), `new`, or `legacy`.

### Changed
- `DSE_URL` / `DSE_ALT_URL` in `bdshare/util/vars.py` now hold the current site (`https://dsebd.org/`, `https://dse.com.bd/`). The legacy hosts moved to the new `DSE_LEGACY_URL` / `DSE_LEGACY_ALT_URL`. Code that read `DSE_URL` expecting the legacy site should switch to `DSE_LEGACY_URL`.
- `get_agm_news()` and `get_company_info()` work only on the legacy site, because dsebd.org has no equivalent data.
- Fetching all instruments' history from dsebd.org is slower than from the legacy site. The API returns at most 500 rows per request, and one day has about 650 instruments, so bdshare fetches the instruments past the cutoff one at a time (in parallel).

### Fixed
- `_safe_num()` removed the minus sign from negative numbers (`"-1.20"` → `1.2`), so falling prices showed up as positive changes, for example in the `change` column of `get_dsex_data()`. Negative values now keep their sign. Cells containing only dashes (`"-"`, `"--"`) still parse as `None`.
- `get_top_twenty_shares()` read the wrong columns: `trade` held the close price and `volume` held the trade count. It now reads the TRADE and VOLUME columns.

## [1.2.6] - 2026-09-25

### Fixed
- Pointed `DSE_URL` and `DSE_ALT_URL` in `bdshare/util/vars.py` at the legacy DSE sites (`https://old.dsebd.org/` and `https://old.dse.com.bd/`). The legacy pages (`latest_share_price_scroll_l.php`, `day_end_archive.php`, etc.) that the scrapers parse are now served from these hosts.

## [1.2.5] - 2026-09-08

### Fixed
- Pinned the optional `mcp` extra to `>=1.0.0,<2` so installs keep using the v1 API expected by `bdshare/mcp_server.py`; this avoids the `mcp` 2.x `FastMCP` → `MCPServer` breakage that caused `bdshare-mcp` to fail immediately after installation.

## [1.2.3] - 2026-07-22

### Added
- `bdshare/indicators.py` — technical indicator helpers (`add_sma`, `add_ema`, `add_rsi`, `add_macd`, `add_bollinger_bands`, `add_indicators`) built on the `ta` library, operating on the OHLCV DataFrames returned by `get_basic_historical_data()`; install with `pip install bdshare[ta]`
- `bdshare/portfolio.py` — `Portfolio`/`Position` classes for tracking cost basis and valuing holdings against live prices (`holdings()`, `valuation()`, `summary()`); one live call for all instruments regardless of portfolio size
- `bdshare/stream.py` — polling-based WebSocket tick streaming (`stream_ticks()`, `TickServer`); broadcasts changed rows from `get_current_trade_data()` to connected clients so another program can subscribe over `ws://` instead of polling itself. DSE has no push API, so this is poll-and-diff under a WebSocket-shaped interface, not true push. Install with `pip install bdshare[stream]`, run with `bdshare-stream`
- `demo/streamlit/streamlit_app.py` — full-feature Streamlit dashboard showcasing every public feature in one app: live trading data, historical charts with `bdshare.indicators` overlays, market movers, news, `bdshare.portfolio` tracking, live-tick polling, and an interactive AI-agent (MCP) tool explorer. Runs via `docker compose up --build streamlit` (`demo/streamlit/Dockerfile`, builds bdshare from local source so unreleased features are included) or locally with `pip install -e ".[ta,stream]"` + `streamlit run demo/streamlit/streamlit_app.py`
- `demo/` reorganized into `demo/flask/`, `demo/streamlit/`, and `demo/node/`, all built from `demo/docker-compose.yml` with a repo-root build context; documented in `demo/README.md` (previously an unrelated generic Flask/Plotly readme with no mention of bdshare or Docker)
- `bdshare-mcp --transport streamable-http --host 0.0.0.0 --port 8000` — the MCP server can now run over the network instead of only stdio, for clients that can't spawn it as a local child process (a different language, another container). Binding beyond loopback auto-disables DNS-rebinding protection, since every legitimate client then arrives with a non-localhost `Host` header
- `demo/node/` — a four-service showcase of consuming bdshare from **outside Python**: an Express UI (`demo/node/server`, never imports bdshare) talking to a FastAPI backend (`demo/node/api`, bdshare functions as JSON REST) over REST, to `bdshare-mcp --transport streamable-http` over MCP via the official `@modelcontextprotocol/sdk`, and to `bdshare-stream` over WebSocket (relayed to the browser). Run via `docker compose up --build node node-api mcp stream` or locally per `demo/README.md`

### Fixed
- `bdshare.BDShareError` (the publicly exported/documented exception) was a **different class** from `bdshare.util.helper.BDShareError`, the one every scraping function actually raises — `except bdshare.BDShareError` silently never caught real errors. `bdshare/__init__.py` now re-exports the same class instead of redefining it
- `demo/app.py`: `convert_to_native_types()` called `pd.isna(obj)` before checking whether `obj` was a list/dict, crashing with `ValueError: The truth value of an array... is ambiguous` on any chart request; container types are now checked first
- `demo/app.py`: `get_available_tickers()` checked for a `trading_code` column that doesn't exist on `get_current_trade_data()`'s output (`symbol` does), so it always silently fell back to the hardcoded stock list
- `demo/Dockerfile`: base image `python:3.11-slim-buster` is EOL (Debian Buster archived), so `apt-get update` would fail on a fresh build; switched to `python:3.11-slim`

## [1.2.2] - 2026-07-22

### Added
- Optional `as_polars=True` parameter across all data-fetching functions to return `polars.DataFrame` instead of `pandas.DataFrame` (requires `pip install bdshare[polars]`)
- `get_market_status()` — current market status (Open, Closed, Holiday, etc.)
- `get_top_twenty_shares()` — top twenty shares by traded volume
- MCP ([Model Context Protocol](https://modelcontextprotocol.io/)) server (`bdshare/mcp_server.py`) exposing 15 tools so AI agents (Claude Desktop, Claude Code, etc.) can call live DSE data directly; install with `pip install bdshare[mcp]`, run with `bdshare-mcp`

### Changed
- Renamed `get_top_gainers_losers()` → `get_top_ten_gainers_losers()`; returned columns changed from `symbol, ltp, change` to `symbol, close, high, low, ycp, change`

### Removed
- `get_sector_performance()` (module function and `BDShare.get_sector_performance()`) — no aliased replacement; use `get_top_twenty_shares()` instead

### Fixed
- Bundled the missing Sectigo DV R36 intermediate certificate so requests to dsebd.org verify correctly instead of relying on an incomplete chain
- Corrected `DSE_ALT_URL` fallback domain to `dse.com.bd`
- `get_corporate_announcements()` and `get_price_sensitive_news()` always raised `BDShareError` — the row parser assumed each news item was one `<tr>` with 4 `<td>`s, but DSE renders each field (`Trading Code:`, `News Title:`, `News:`, `Post Date:`) as its own `<th>`/`<td>` row pair
- `as_polars=True` could crash with `unexpected value while building Series of type String; found value of type Float64: NaN` on tables mixing strings and missing values (e.g. `get_company_info()`); NaN now converts to a proper polars null instead
- Corrected `usage.rst`/README documentation that had `get_historical_data()`/`get_basic_historical_data()` mislabeled as the deprecated aliases — `get_hist_data()`/`get_basic_hist_data()` are the deprecated ones

## [1.2.1] - 2026-02-22

### Added
- Added code filter on market index 

## [1.2.0] - 2026-02-21

### Changed
- Updated 

## [1.1.6] - 2026-02-20

### Changed
- Updated `readthedocs` structure

## [1.1.5] - 2026-02-20

### Changed
- Renamed `get_hist_data()` → `get_historical_data()` (improved readability)
- Renamed `get_basic_hist_data()` → `get_basic_historical_data()` (improved readability)
- Renamed `get_market_inf()` → `get_market_info()` (improved readability)
- Renamed `get_market_inf_more_data()` → `get_market_info_more_data()` (improved readability)
- Renamed `get_company_inf()` → `get_company_info()` (improved readability)

### Deprecated
- `get_hist_data()` — still callable but emits `DeprecationWarning`; will be removed in 2.0.0
- `get_basic_hist_data()` — still callable but emits `DeprecationWarning`; will be removed in 2.0.0
- `get_market_inf()` — still callable but emits `DeprecationWarning`; will be removed in 2.0.0
- `get_market_inf_more_data()` — still callable but emits `DeprecationWarning`; will be removed in 2.0.0
- `get_company_inf()` — still callable but emits `DeprecationWarning`; will be removed in 2.0.0

### Added
- `BDShareError` custom exception — all network and scraping failures now raise this instead of silently printing and returning `None`
- Shared `requests.Session` (`_session`) across all modules — reuses TCP connections for significantly faster repeated calls
- Exponential back-off retry logic in `safe_get()` — pauses 0.2 s → 0.4 s → 0.8 s between attempts before raising `BDShareError`
- Fallback URL support in `safe_get()` — primary and alternate DSE endpoints tried within the same retry attempt
- `lxml`-based HTML parsing in `_fetch_table()` with `html.parser` fallback — replaces `html5lib` (~10× faster)
- `_safe_num()` helper — all scraped values now returned as typed numerics (`float`/`int`) instead of raw strings
- `_parse_trade_rows()` and `_filter_symbol()` internal helpers in `trading.py` — eliminate duplicated parsing logic between `get_current_trade_data()` and `get_dsex_data()`
- `get_news()` unified dispatcher — accepts `news_type` of `'all'`, `'agm'`, `'corporate'`, or `'psn'`
- `get_corporate_announcements()` and `get_price_sensitive_news()` — previously missing functions now fully implemented
- Column count guards (`len(cols) < N`) across all table parsers — malformed rows are skipped rather than raising `IndexError`
- Backward-compatibility aliases for all renamed functions with `DeprecationWarning`
- Type hints throughout all public functions
- Comprehensive docstrings with parameter and return documentation

### Fixed
- `get_agm_news()`: corrected field name typo `agmData` → `agmDate`
- `get_agm_news()`: corrected field name typo `vanue` → `venue`
- `get_market_depth_data()`: no longer creates a new `requests.Session` on every retry iteration
- `get_basic_hist_data()`: redundant double `sort_index()` call removed
- `get_hist_data()` and `get_close_price_data()`: no longer silently return `None` on empty results
- `RateLimiter` in `__init__.py`: switched from `time.time()` to `time.monotonic()` for reliable elapsed-time measurement

### Removed
- `html5lib` as the default parser — replaced by `lxml` with `html.parser` fallback
- Silent `print(e)` error handling — all error paths now raise `BDShareError`
- Dead `timeout` parameter from `BDShare.configure()` — it had no effect

## [1.1.4] - 2025-09-16

### Added

- Enhanced error handling and robustness across all functions
- Improved parameter handling for news functions
- Better file path resolution for utility functions
- Comprehensive fallback mechanisms for network issues

### Changed

- Fixed get_all_news() function to support date range parameters as documented
- Enhanced market info functions with better error handling
- Improved Store utility with proper file saving mechanism
- Fixed Tickers utility with correct file path resolution

### Fixed

- All major function issues identified in testing (18/18 functions now working)
- Parameter signature mismatches in news functions
- HTML parsing errors in market data functions
- File saving issues in Store utility
- Missing tickers.json file dependency

## [1.1.2] - 2024-12-31

### Added

- n/a

### Changed

- update tests

### Fixed

- n/a

## [1.1.1] - 2024-12-31

### Added

- n/a

### Changed

- update runner

### Fixed

- n/a

## [1.1.0] - 2024-12-31

### Added

- new function for getting company info

### Changed

- n/a

### Fixed

- n/a

## [1.0.4] - 2024-12-30

### Added

- n/a

### Changed

- changed lint

### Fixed

- fixed typo

## [1.0.3] - 2024-07-29

### Added

- n/a

### Changed

- n/a

### Fixed

- check fix for latest P/E url [#6]

## [1.0.2] - 2024-07-29

### Added

- n/a

### Changed

- n/a

### Fixed

- fixed latest P/E url [#6]

## [1.0.0] - 2024-03-04

### Added

- Updated docs

### Changed

- n/a

## [0.7.2] - 2024-03-04

### Added

- Updated docs

### Changed

- n/a

## [0.7.1] - 2024-03-04

### Added

- n/a

### Changed

- fixed market depth data api

## [0.7.0] - 2024-03-04

### Added

- n/a

### Changed

- n/a

## [0.6.0] - 2024-03-03

### Added

- n/a

### Changed

- n/a

## [0.5.1] - 2024-02-29

### Added

- n/a

### Changed

- n/a

## [0.5.0] - 2024-02-29

### Added

- fixed store datafrave to csv file method

### Changed

- n/a

## [0.4.0] - 2023-03-12

### Added

- n/a

### Changed

- changed package manager

## [0.3.2] - 2022-10-10

### Added

- n/a

### Changed

- n/a

## [0.3.1] - 2022-06-15

### Added

- n/a

### Changed

- n/a

## [0.2.1] - 2021-08-01

### Added

-

### Changed

- `get_current_trading_code()`

## [0.2.0] - 2021-06-01

### Added

- added get_market_depth_data
- added get_dsex_data
- added 'dse.com.bd' as redundant

### Changed

- Changed documentation
- changed get_agm_news
- changed get_all_news

## [0.1.4] - 2020-08-22

### Added

- added get_market_inf_more_data

### Changed

- Changed documentation

## [0.1.3] - 2020-08-20

### Added

- html5lib
- added get params

### Changed

- post request to get

## [0.1.2] - 2020-05-21

### Added

- modified index declaration

## [0.1.1] - 2020-05-20

### Added

- modified index declaration

## [0.1.0] - 2020-04-08

### Added

- added git tag
- `VERSION.txt`

### Changed

- `setup.py`
- `HISTORY.md` to `CHANGELOG.md`

## [0.0.1] - 2020-04-06

### Added

- `get_hist_data(), get_current_trade_data()`
- `HISTORY.md`
