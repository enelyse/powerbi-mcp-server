#!/usr/bin/env python3
"""Example: print basic information about the active Power BI model."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from powerbi_mcp.powerbi_connector import PowerBIConnector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Connect to the currently running Power BI Desktop instance and "
            "print model metadata along with the available tables."
        )
    )
    parser.add_argument(
        "--workspace",
        help=(
            "Optional workspace name to target. When omitted, the most recently "
            "used Power BI workspace is selected."
        ),
    )
    parser.add_argument(
        "--include-columns",
        action="store_true",
        help="Include column details for each table (slower).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the response as JSON instead of a pretty text summary.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    connector = PowerBIConnector()

    try:
        result = connector.connect(args.workspace)
        if not result.get("success"):
            print(f"Connection failed: {result.get('error', 'unknown error')}", file=sys.stderr)
            return 1

        model_info = connector.get_model_info()
        tables = connector.list_tables(include_columns=args.include_columns)

        payload: dict[str, Any] = {
            "model": model_info,
            "tables": tables,
        }

        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"Model: {model_info['name']} (compat level {model_info['compatibility_level']})")
            print(f"Tables: {model_info['tables_count']} | Measures: {model_info['measures_count']}")
            print()
            for table in tables:
                print(f"- {table['name']} (columns: {table['columns_count']} | measures: {table['measures_count']})")
                if args.include_columns:
                    for column in table.get("columns", []):
                        hidden = " (hidden)" if column.get("is_hidden") else ""
                        print(f"    · {column['name']} [{column['data_type']}] {hidden}")

        return 0
    finally:
        connector.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
