#!/usr/bin/env python3
"""Example: analyze a DAX expression using the DAXOptimizer helper."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from powerbi_mcp.dax_optimizer import DAXOptimizer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the DAX optimizer against a provided DAX expression."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--expr",
        help="Inline DAX expression to analyze.",
    )
    group.add_argument(
        "--file",
        type=Path,
        help="Path to a .dax/.txt file containing the DAX expression.",
    )
    parser.add_argument(
        "--context",
        help="Optional context (e.g. 'slow measure for high cardinality table')",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the full optimizer output as JSON.",
    )
    return parser.parse_args()


def load_expression(args: argparse.Namespace) -> str:
    if args.expr:
        return args.expr.strip()
    try:
        return args.file.read_text(encoding="utf-8").strip()
    except OSError as exc:
        print(f"Failed to read DAX expression: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


def main() -> int:
    args = parse_args()
    dax = load_expression(args)

    if not dax:
        print("Empty DAX expression provided.", file=sys.stderr)
        return 1

    optimizer = DAXOptimizer()
    analysis = optimizer.optimize(dax, context=args.context)

    if args.json:
        print(json.dumps(analysis, indent=2))
        return 0

    print("Original Expression:")
    print("--------------------")
    print(dax)
    print()

    print("Complexity:")
    for key, value in analysis["complexity"].items():
        print(f"  {key}: {value}")

    print("\nIssues:")
    for issue in analysis["issues"]:
        print(f"  - [{issue['severity']}] {issue['name']}: {issue['description']}")

    print("\nSuggestions:")
    for suggestion in analysis["suggestions"]:
        print(f"  - {suggestion}")

    optimized = analysis.get("optimized_version")
    if optimized:
        print("\nOptimized Version:")
        print("------------------")
        print(optimized)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
