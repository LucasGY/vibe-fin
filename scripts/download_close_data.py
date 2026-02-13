#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf


TICKER_MAP = {
    "VIX": "^VIX",
    "SPY": "SPY",
    "QQQ": "QQQ",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download close prices for VIX, SPY, and QQQ."
    )
    parser.add_argument(
        "--start",
        default="1998-01-01",
        help="Start date in YYYY-MM-DD format (default: 1998-01-01).",
    )
    parser.add_argument(
        "--end",
        default=date.today().isoformat(),
        help="End date in YYYY-MM-DD format, inclusive (default: today).",
    )
    parser.add_argument(
        "--out",
        default="data/close_prices.csv",
        help="Output CSV path (default: data/close_prices.csv).",
    )
    return parser.parse_args()


def parse_iso_date(value: str, arg_name: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{arg_name} must be YYYY-MM-DD, got: {value}") from exc


def download_close_prices(start: date, end: date) -> pd.DataFrame:
    if start > end:
        raise ValueError(f"start date {start} must be <= end date {end}")

    tickers = list(TICKER_MAP.values())

    # yfinance `end` is exclusive, so add one day to include the requested end date.
    raw = yf.download(
        tickers=tickers,
        start=start.isoformat(),
        end=(end + timedelta(days=1)).isoformat(),
        interval="1d",
        auto_adjust=False,
        progress=False,
        group_by="column",
        threads=True,
    )

    if raw.empty:
        raise RuntimeError("No data returned from yfinance.")

    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]

    out = pd.DataFrame(index=close.index)
    for name, ticker in TICKER_MAP.items():
        if isinstance(close, pd.DataFrame) and ticker in close.columns:
            out[name] = close[ticker]
        elif "Close" in close.columns and len(TICKER_MAP) == 1:
            out[name] = close["Close"]
        else:
            raise RuntimeError(f"Missing close data for ticker: {ticker}")

    out.index.name = "Date"
    return out.sort_index()


def main() -> None:
    args = parse_args()
    start = parse_iso_date(args.start, "--start")
    end = parse_iso_date(args.end, "--end")

    close_prices = download_close_prices(start=start, end=end)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    close_prices.to_csv(out_path, float_format="%.6f")

    print(
        f"Saved {len(close_prices)} rows for {', '.join(TICKER_MAP.keys())} "
        f"from {start} to {end} -> {out_path.resolve()}"
    )


if __name__ == "__main__":
    main()
