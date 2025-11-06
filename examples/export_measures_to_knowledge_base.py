#!/usr/bin/env python3
"""Example: export measures from Power BI Desktop into the knowledge base."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from powerbi_mcp.export_measures import MeasureExporter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Use MeasureExporter to copy measures from the active Power BI Desktop "
            "model into the local knowledge base JSON file."
        )
    )
    parser.add_argument(
        "--project",
        help="Override the project name stored for exported measures (defaults to model name).",
    )
    parser.add_argument(
        "--tables",
        nargs="+",
        help="Limit export to specific table names. When omitted, all measures are exported.",
    )
    return parser.parse_args()


def export_all(project: Optional[str]) -> int:
    exporter = MeasureExporter()
    result = exporter.export_all_measures(project_name=project)

    if not result.get("success"):
        print(f"Export failed: {result.get('error', 'unknown error')}", file=sys.stderr)
        return 1

    print(f"Exported {result['exported']} measures (skipped {result['skipped']}).")
    exporter.bridge.print_stats()
    return 0


def export_tables(tables: List[str], project: Optional[str]) -> int:
    exporter = MeasureExporter()
    result = exporter.export_selected_tables(table_names=tables, project_name=project)

    if not result.get("success"):
        print(f"Export failed: {result.get('error', 'unknown error')}", file=sys.stderr)
        return 1

    print(f"Exported {result['exported']} measures from {len(tables)} table(s).")
    exporter.bridge.print_stats()
    return 0


def main() -> int:
    args = parse_args()

    if args.tables:
        return export_tables(args.tables, args.project)
    return export_all(args.project)


if __name__ == "__main__":
    raise SystemExit(main())
