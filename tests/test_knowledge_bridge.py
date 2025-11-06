from __future__ import annotations

from powerbi_mcp.knowledge_bridge import KnowledgeBaseBridge


def test_add_and_search_measure(tmp_path) -> None:
    kb_path = tmp_path / "kb.json"
    bridge = KnowledgeBaseBridge(mcp_knowledge_path=kb_path)

    # ensure the knowledge base file is created
    assert kb_path.exists()

    added = bridge.add_measure(
        name="Total Sales",
        dax="SUM(Sales[Amount])",
        description="Sum of sales amount",
        tags=["sales"],
        project="Demo",
        table="Sales",
    )
    assert added is True

    # duplicate insert should be ignored
    duplicate = bridge.add_measure(
        name="Total Sales",
        dax="SUM(Sales[Amount])",
        description="Duplicate",
    )
    assert duplicate is False

    search_results = bridge.search_measures("sales")
    assert any(measure["name"] == "Total Sales" for measure in search_results)
