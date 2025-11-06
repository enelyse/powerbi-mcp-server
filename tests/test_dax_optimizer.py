from __future__ import annotations

from powerbi_mcp.dax_optimizer import DAXOptimizer


def test_optimize_detects_calculate_redundancy() -> None:
    optimizer = DAXOptimizer()
    dax_expression = "CALCULATE(CALCULATE(SUM(Sales[Amount])))"

    analysis = optimizer.optimize(dax_expression)

    issue_names = {issue["name"] for issue in analysis["issues"]}
    assert "CALCULATE redundancy" in issue_names
    assert analysis["optimized_version"] is not None
