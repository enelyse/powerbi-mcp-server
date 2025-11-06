"""Top-level package for the Power BI MCP server integration."""

from __future__ import annotations

from .dax_optimizer import DAXOptimizer
from .export_measures import MeasureExporter
from .knowledge_bridge import KnowledgeBaseBridge
from .powerbi_connector import PowerBIConnector
from .server import PowerBIMCPServer

__version__ = "0.1.0-alpha"

__all__: list[str] = [
    "PowerBIMCPServer",
    "PowerBIConnector",
    "DAXOptimizer",
    "KnowledgeBaseBridge",
    "MeasureExporter",
    "__version__",
]
