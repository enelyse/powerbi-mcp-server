"""
Power BI MCP Server
Main server that connects Claude to Power BI Desktop
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Optional
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
)

# Import your modules
from .powerbi_connector import PowerBIConnector
from .knowledge_bridge import KnowledgeBaseBridge
from .export_measures import MeasureExporter

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PowerBIMCPServer:
    """MCP Server for Power BI Desktop integration."""
    
    def __init__(self) -> None:
        self.server: Server = Server("powerbi-mcp-server")
        self.connector: PowerBIConnector = PowerBIConnector()
        self.knowledge_bridge: KnowledgeBaseBridge = KnowledgeBaseBridge()
        self.exporter: MeasureExporter = MeasureExporter()
        self._is_connected: bool = False
    
    async def setup_handlers(self) -> None:
        """Setup all MCP protocol handlers."""
        
        # ============================================
        # RESOURCES
        # ============================================
        
        @self.server.list_resources()
        async def handle_list_resources() -> list[Resource]:
            """List available Power BI resources."""
            resources = []
            
            if self._is_connected:
                try:
                    tables = self.connector.list_tables()
                    for table in tables:
                        resources.append(Resource(
                            uri=f"powerbi://table/{table['name']}",
                            name=f"Table: {table['name']}",
                            description=f"Columns: {table['columns_count']}, Measures: {table['measures_count']}",
                            mimeType="application/json"
                        ))
                except Exception as e:
                    logger.error(f"Error listing resources: {e}")
            
            return resources
        
        @self.server.read_resource()
        async def handle_read_resource(uri: str) -> str:
            """Read Power BI resource details."""
            if not self._is_connected:
                return json.dumps({"error": "Not connected to Power BI"})
            
            if uri.startswith("powerbi://table/"):
                table_name = uri.replace("powerbi://table/", "")
                schema = self.connector.get_table_schema(table_name)
                return json.dumps(schema, indent=2)
            
            raise ValueError(f"Unknown resource URI: {uri}")
        
        # ============================================
        # TOOLS
        # ============================================
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            """List all available Power BI tools."""
            return [
                # Connection Tools
                Tool(
                    name="connect_powerbi",
                    description="Connect to running Power BI Desktop instance",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "workspace_name": {
                                "type": "string",
                                "description": "Optional: specific workspace name"
                            }
                        },
                        "required": []
                    }
                ),
                
                Tool(
                    name="get_model_info",
                    description="Get information about the connected Power BI model",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                
                # Table Tools
                Tool(
                    name="list_tables",
                    description="List all tables in the Power BI model",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "include_columns": {
                                "type": "boolean",
                                "description": "Include column details"
                            }
                        },
                        "required": []
                    }
                ),
                
                Tool(
                    name="get_table_schema",
                    description="Get detailed schema of a specific table",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "Name of the table"
                            }
                        },
                        "required": ["table_name"]
                    }
                ),
                
                # Measure Tools
                Tool(
                    name="list_measures",
                    description="List all measures in the model",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "Optional: filter by table name"
                            }
                        },
                        "required": []
                    }
                ),
                
                Tool(
                    name="create_measure",
                    description="Create a new DAX measure in Power BI",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "Table to add the measure to"
                            },
                            "measure_name": {
                                "type": "string",
                                "description": "Name for the new measure"
                            },
                            "dax_expression": {
                                "type": "string",
                                "description": "DAX expression"
                            },
                            "format_string": {
                                "type": "string",
                                "description": "Optional: format string"
                            },
                            "description": {
                                "type": "string",
                                "description": "Optional: description"
                            }
                        },
                        "required": ["table_name", "measure_name", "dax_expression"]
                    }
                ),
                
                Tool(
                    name="create_calculated_column",
                    description="Create a calculated column in a table",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "Table name"
                            },
                            "column_name": {
                                "type": "string",
                                "description": "Column name"
                            },
                            "dax_expression": {
                                "type": "string",
                                "description": "DAX expression"
                            },
                            "data_type": {
                                "type": "string",
                                "description": "Optional: data type"
                            }
                        },
                        "required": ["table_name", "column_name", "dax_expression"]
                    }
                ),
                
                # DAX Execution
                Tool(
                    name="execute_dax",
                    description="Execute a DAX query against the model",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "DAX query to execute"
                            }
                        },
                        "required": ["query"]
                    }
                ),
                
                Tool(
                    name="validate_dax",
                    description="Validate DAX syntax without executing",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "dax_expression": {
                                "type": "string",
                                "description": "DAX expression to validate"
                            }
                        },
                        "required": ["dax_expression"]
                    }
                ),
                
                # Relationship Tools
                Tool(
                    name="get_relationships",
                    description="Get all relationships in the model",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                
                # Knowledge Base Tools
                Tool(
                    name="export_measures_to_knowledge",
                    description="Export all measures from current Power BI file to knowledge base",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_name": {
                                "type": "string",
                                "description": "Optional: project name for these measures"
                            }
                        },
                        "required": []
                    }
                ),
                
                Tool(
                    name="search_knowledge_base",
                    description="Search the DAX knowledge base for similar patterns",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query"
                            }
                        },
                        "required": ["query"]
                    }
                ),
                
                Tool(
                    name="get_knowledge_stats",
                    description="Get statistics about the knowledge base",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
            ]
        
        # ============================================
        # TOOL HANDLERS
        # ============================================
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict | None) -> list[TextContent]:
            """Handle tool execution."""
            try:
                # Connection Tools
                if name == "connect_powerbi":
                    workspace_name = arguments.get("workspace_name") if arguments else None
                    result = self.connector.connect(workspace_name)
                    if result["success"]:
                        self._is_connected = True
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "get_model_info":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected. Use connect_powerbi first"}))]
                    result = self.connector.get_model_info()
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                # Table Tools
                elif name == "list_tables":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    include_columns = arguments.get("include_columns", False) if arguments else False
                    result = self.connector.list_tables(include_columns)
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "get_table_schema":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    result = self.connector.get_table_schema(arguments["table_name"])
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                # Measure Tools
                elif name == "list_measures":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    table_name = arguments.get("table_name") if arguments else None
                    result = self.connector.list_measures(table_name)
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "create_measure":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    result = self.connector.create_measure(
                        table_name=arguments["table_name"],
                        measure_name=arguments["measure_name"],
                        dax_expression=arguments["dax_expression"],
                        format_string=arguments.get("format_string"),
                        description=arguments.get("description")
                    )
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "create_calculated_column":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    result = self.connector.create_calculated_column(
                        table_name=arguments["table_name"],
                        column_name=arguments["column_name"],
                        dax_expression=arguments["dax_expression"],
                        data_type=arguments.get("data_type")
                    )
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                # DAX Execution
                elif name == "execute_dax":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    result = self.connector.execute_dax(arguments["query"])
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "validate_dax":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    result = self.connector.validate_dax(arguments["dax_expression"])
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                # Relationships
                elif name == "get_relationships":
                    if not self._is_connected:
                        return [TextContent(type="text", text=json.dumps({"error": "Not connected"}))]
                    result = self.connector.get_relationships()
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                # Knowledge Base Tools
                elif name == "export_measures_to_knowledge":
                    project_name = arguments.get("project_name") if arguments else None
                    result = self.exporter.export_all_measures(project_name)
                    return [TextContent(type="text", text=json.dumps(result, indent=2))]
                
                elif name == "search_knowledge_base":
                    results = self.knowledge_bridge.search_measures(arguments["query"])
                    return [TextContent(type="text", text=json.dumps(results, indent=2))]
                
                elif name == "get_knowledge_stats":
                    stats = self.knowledge_bridge.get_stats()
                    return [TextContent(type="text", text=json.dumps(stats, indent=2))]
                
                else:
                    raise ValueError(f"Unknown tool: {name}")
            
            except Exception as e:
                logger.error(f"Error executing tool {name}: {e}")
                return [TextContent(
                    type="text",
                    text=json.dumps({"error": str(e)})
                )]


async def _main_async() -> None:
    """Run the MCP server inside an asyncio event loop."""
    logger.info("Starting Power BI MCP Server...")
    
    server_instance = PowerBIMCPServer()
    await server_instance.setup_handlers()
    
    async with stdio_server() as (read_stream, write_stream):
        await server_instance.server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="powerbi-mcp-server",
                server_version="0.1.0",
                capabilities=server_instance.server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                )
            )
        )


def main() -> None:
    """Synchronous entry point for console scripts."""
    asyncio.run(_main_async())


if __name__ == "__main__":
    main()
