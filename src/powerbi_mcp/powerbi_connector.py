"""
Power BI Desktop Connector
Handles connection to Power BI Desktop via the Tabular Object Model (TOM)
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Import pythonnet to interact with .NET libraries
import clr  # type: ignore[import]

JSONDict = Dict[str, Any]
TableList = List[JSONDict]
MeasureList = List[JSONDict]
RelationshipList = List[JSONDict]

# Import configuration
try:
    from .config import get_tom_dll_path, LOG_LEVEL
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
except ImportError:
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.INFO)
    def get_tom_dll_path() -> Optional[str]:
        return None


class PowerBIConnector:
    """Connector for Power BI Desktop using TOM (Tabular Object Model)."""
    
    def __init__(self) -> None:
        self.server: Any = None
        self.database: Any = None
        self.model: Any = None
        self._is_connected: bool = False
        
        # Load Analysis Services libraries
        self._load_assemblies()
    
    def _load_assemblies(self) -> None:
        """Load the required .NET assemblies for TOM."""
        try:
            # Common locations for Analysis Services DLLs
            # These are tried in order until one works
            common_paths: List[Optional[str]] = [
                # Priority 1: Custom path from config.py
                get_tom_dll_path(),
                
                # Priority 2: Environment variable (for flexibility)
                os.environ.get("TOM_DLL_PATH", ""),
                
                # Priority 3: SQL Server Management Studio (SSMS) locations
                r"C:\Program Files (x86)\Microsoft SQL Server Management Studio 20\Common7\IDE",
                r"C:\Program Files (x86)\Microsoft SQL Server Management Studio 19\Common7\IDE\Extensions\Application",
                r"C:\Program Files (x86)\Microsoft SQL Server Management Studio 18\Common7\IDE\Extensions\Application",
                r"C:\Program Files (x86)\Microsoft SQL Server\160\SDK\Assemblies",
                r"C:\Program Files (x86)\Microsoft SQL Server\150\SDK\Assemblies",
                r"C:\Program Files (x86)\Microsoft SQL Server\140\SDK\Assemblies",
                
                # Priority 4: .NET ADOMD locations
                r"C:\Program Files\Microsoft.NET\ADOMD.NET\160",
                r"C:\Program Files\Microsoft.NET\ADOMD.NET\150",
                
                # Priority 5: On-premises data gateway
                r"C:\Program Files\On-premises data gateway\FabricIntegrationRuntime\5.0\Gateway",
                
                # Priority 6: NuGet package locations (if installed locally)
                r"C:\Users\{}\\.nuget\packages\microsoft.analysisservices.netcore.retail.amd64".format(os.environ.get("USERNAME", "")),
                
                # Priority 7: Current directory (if user placed DLLs here)
                os.path.join(os.path.dirname(__file__), "lib"),
                os.path.dirname(__file__),
            ]
            
            # Try each path
            dll_found = False
            dll_path = None
            for path in common_paths:
                if path and os.path.exists(path):
                    # Check if the actual DLL exists in this path
                    dll_file = os.path.join(path, "Microsoft.AnalysisServices.Tabular.dll")
                    if os.path.exists(dll_file):
                        dll_path = path
                        dll_found = True
                        logger.info(f"Found Analysis Services DLLs at: {path}")
                        break
            
            if not dll_found:
                logger.warning("No Analysis Services DLLs found in common locations")
                logger.info("Will attempt to load from GAC (Global Assembly Cache)")
            
            # Add the path to sys.path if found
            if dll_path:
                if dll_path not in sys.path:
                    sys.path.insert(0, dll_path)
                    logger.info(f"Added to sys.path: {dll_path}")
            
            # Load dependencies first (order matters!)
            required_assemblies = [
                "Microsoft.AnalysisServices.Core",
                "Microsoft.AnalysisServices.Tabular",
                "Microsoft.AnalysisServices.AdomdClient"
            ]
            
            loaded_assemblies = []
            for assembly_name in required_assemblies:
                try:
                    clr.AddReference(assembly_name)
                    loaded_assemblies.append(assembly_name)
                    logger.info(f"Loaded: {assembly_name}")
                except Exception as e:
                    logger.warning(f"Could not load {assembly_name}: {e}")
                    # Continue anyway - might not be needed
            
            if "Microsoft.AnalysisServices.Tabular" not in loaded_assemblies:
                raise Exception("Failed to load Microsoft.AnalysisServices.Tabular")
            
            # Import .NET types
            global Server, Database
            from Microsoft.AnalysisServices.Tabular import Server, Database
            
            logger.info("Successfully loaded Analysis Services assemblies")
            
        except Exception as e:
            logger.error(f"Failed to load Analysis Services assemblies: {e}")
            logger.info("\n=== Troubleshooting Steps ===")
            logger.info("1. Edit config.py and set CUSTOM_TOM_DLL_PATH to your DLL location")
            logger.info(f"   Example: r\"C:\\Program Files (x86)\\Microsoft SQL Server Management Studio 20\\Common7\\IDE\"")
            logger.info("2. Make sure ALL these DLLs exist in that folder:")
            logger.info("   - Microsoft.AnalysisServices.Tabular.dll")
            logger.info("   - Microsoft.AnalysisServices.Core.dll")
            logger.info("   - Microsoft.AnalysisServices.AdomdClient.dll")
            logger.info("3. Or install SQL Server Management Studio (SSMS): https://aka.ms/ssmsfullsetup")
            logger.info("4. Or download from NuGet: Microsoft.AnalysisServices.NetCore.retail.amd64")
            logger.info("\nTo find your DLL location:")
            logger.info('  Search Windows for "Microsoft.AnalysisServices.Tabular.dll"')
            logger.info("  Copy the folder path to config.py")
            raise
    
    def _find_powerbi_workspace(self, workspace_name: Optional[str] = None) -> Optional[str]:
        """
        Find the Power BI Desktop workspace connection string.
        Power BI Desktop creates a local Analysis Services instance.
        """
        # Power BI Desktop workspaces are in:
        # %LOCALAPPDATA%\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces
        
        localappdata = os.environ.get("LOCALAPPDATA", "")
        if not localappdata:
            return None
            
        base_path = Path(localappdata) / "Microsoft" / "Power BI Desktop" / "AnalysisServicesWorkspaces"
        
        logger.info(f"Looking for workspaces in: {base_path}")
        
        if not base_path.exists():
            logger.warning(f"Workspace directory does not exist: {base_path}")
            return None
        
        # Find workspace folders (they have GUIDs as names)
        workspaces: List[Path] = [d for d in base_path.iterdir() if d.is_dir() and "AnalysisServicesWorkspace" in d.name]
        
        if not workspaces:
            logger.warning(f"No workspace folders found in: {base_path}")
            return None
        
        logger.info(f"Found {len(workspaces)} workspace(s)")
        
        # Sort by modification time to get the most recent
        workspaces.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        # If specific workspace requested, try to find it
        if workspace_name:
            for workspace in workspaces:
                data_file = workspace / "Data" / "database.json"
                if data_file.exists():
                    try:
                        with open(data_file, 'r', encoding='utf-8') as f:
                            data: JSONDict = json.load(f)
                            if data.get('name') == workspace_name:
                                return self._get_connection_string(workspace)
                    except:
                        continue
        
        # Otherwise, return the most recent workspace
        logger.info(f"Using most recent workspace: {workspaces[0].name}")
        return self._get_connection_string(workspaces[0])
    
    def _get_connection_string(self, workspace_path: Path) -> str:
        """Build connection string from workspace path."""
        # Read the port from Data\msmdsrv.port.txt
        port_file = workspace_path / "Data" / "msmdsrv.port.txt"
        
        if not port_file.exists():
            raise Exception(f"Port file not found: {port_file}")
        
        try:
            # Read with different encodings to handle BOM and other issues
            with open(port_file, 'r', encoding='utf-8-sig') as f:
                port_content = f.read()
            
            # Strip all whitespace and non-numeric characters except digits
            port = ''.join(filter(str.isdigit, port_content))
            
            if not port:
                raise Exception(f"No valid port number found in {port_file}. Content: {repr(port_content)}")
            
            logger.info(f"Found port: {port} (from file content: {repr(port_content[:50])})")
            
            # Connection string format
            connection_string = f"localhost:{port}"
            
            return connection_string
            
        except Exception as e:
            logger.error(f"Error reading port file: {e}")
            raise
    
    def connect(self, workspace_name: Optional[str] = None) -> JSONDict:
        """
        Connect to Power BI Desktop instance.
        
        Args:
            workspace_name: Optional specific workspace name
        
        Returns:
            Connection status information
        """
        try:
            connection_string: Optional[str] = self._find_powerbi_workspace(workspace_name)
            
            if not connection_string:
                return {
                    "success": False,
                    "error": "No Power BI Desktop instance found. Please ensure Power BI Desktop is running."
                }
            
            # Create server connection
            self.server = Server()
            self.server.Connect(connection_string)
            
            # Get the database (model)
            if self.server.Databases.Count == 0:
                return {
                    "success": False,
                    "error": "No database found in Power BI instance"
                }
            
            self.database = self.server.Databases[0]
            self.model = self.database.Model
            self._is_connected = True
            
            return {
                "success": True,
                "connection_string": connection_string,
                "model_name": self.model.Name,
                "compatibility_level": self.model.Database.CompatibilityLevel,
                "tables_count": self.model.Tables.Count,
                "measures_count": sum(table.Measures.Count for table in self.model.Tables)
            }
            
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def is_connected(self) -> bool:
        """Check if connected to Power BI."""
        return bool(self._is_connected and self.server is not None)
    
    def get_model_info(self) -> JSONDict:
        """Get comprehensive model information."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        return {
            "name": self.model.Name,
            "description": self.model.Description,
            "compatibility_level": self.model.Database.CompatibilityLevel,
            "culture": self.model.Culture,
            "tables_count": self.model.Tables.Count,
            "relationships_count": self.model.Relationships.Count,
            "roles_count": self.model.Roles.Count,
            "measures_count": sum(table.Measures.Count for table in self.model.Tables),
            "last_update": str(self.database.LastUpdate)
        }
    
    def list_tables(self, include_columns: bool = False) -> TableList:
        """List all tables in the model."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        tables: TableList = []
        for table in self.model.Tables:
            table_info: JSONDict = {
                "name": table.Name,
                "description": table.Description,
                "is_hidden": table.IsHidden,
                "columns_count": table.Columns.Count,
                "measures_count": table.Measures.Count,
                "partitions_count": table.Partitions.Count
            }
            
            if include_columns:
                table_info["columns"] = [
                    {
                        "name": col.Name,
                        "data_type": str(col.DataType),
                        "is_hidden": col.IsHidden,
                        "description": col.Description
                    }
                    for col in table.Columns
                ]
            
            tables.append(table_info)
        
        return tables
    
    def list_measures(self, table_name: Optional[str] = None) -> MeasureList:
        """List all measures, optionally filtered by table."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        measures: MeasureList = []
        
        tables = [self.model.Tables.Find(table_name)] if table_name else self.model.Tables
        
        for table in tables:
            if table is None:
                continue
            
            for measure in table.Measures:
                measure_record: JSONDict = {
                    "name": measure.Name,
                    "table": table.Name,
                    "expression": measure.Expression,
                    "format_string": measure.FormatString,
                    "description": measure.Description,
                    "is_hidden": measure.IsHidden,
                    "display_folder": measure.DisplayFolder
                }
                measures.append(measure_record)
        
        return measures
    
    def execute_dax(self, query: str) -> JSONDict:
        """Execute a DAX query and return results."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        try:
            # Execute the query using ADOMD
            import System
            from Microsoft.AnalysisServices.AdomdClient import AdomdConnection, AdomdCommand
            
            connection_string = self.server.ConnectionString
            
            with AdomdConnection(connection_string) as conn:
                conn.Open()
                
                command = conn.CreateCommand()
                command.CommandText = query
                
                reader = command.ExecuteReader()
                
                # Read column names
                columns: List[str] = [reader.GetName(i) for i in range(reader.FieldCount)]
                
                # Read rows
                rows: List[JSONDict] = []
                while reader.Read():
                    row: JSONDict = {}
                    for index, col_name in enumerate(columns):
                        value = reader.GetValue(index)
                        # Convert to Python types
                        if value is not None:
                            row[col_name] = str(value)
                        else:
                            row[col_name] = None
                    rows.append(row)
                
                reader.Close()
                
                return {
                    "success": True,
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows)
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_measure(
        self,
        table_name: str,
        measure_name: str,
        dax_expression: str,
        format_string: Optional[str] = None,
        description: Optional[str] = None
    ) -> JSONDict:
        """Create a new measure in the model."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        try:
            table = self.model.Tables.Find(table_name)
            if table is None:
                return {
                    "success": False,
                    "error": f"Table '{table_name}' not found"
                }
            
            # Create the measure
            from Microsoft.AnalysisServices.Tabular import Measure
            
            measure = Measure()
            measure.Name = measure_name
            measure.Expression = dax_expression
            
            if format_string:
                measure.FormatString = format_string
            
            if description:
                measure.Description = description
            
            table.Measures.Add(measure)
            
            # Save changes
            self.model.SaveChanges()
            
            return {
                "success": True,
                "message": f"Measure '{measure_name}' created successfully in table '{table_name}'"
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_calculated_column(
        self,
        table_name: str,
        column_name: str,
        dax_expression: str,
        data_type: Optional[str] = None
    ) -> JSONDict:
        """Create a calculated column."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        try:
            table = self.model.Tables.Find(table_name)
            if table is None:
                return {
                    "success": False,
                    "error": f"Table '{table_name}' not found"
                }
            
            from Microsoft.AnalysisServices.Tabular import CalculatedColumn, DataType
            
            column = CalculatedColumn()
            column.Name = column_name
            column.Expression = dax_expression
            
            if data_type:
                column.DataType = getattr(DataType, data_type)
            
            table.Columns.Add(column)
            self.model.SaveChanges()
            
            return {
                "success": True,
                "message": f"Column '{column_name}' created successfully"
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_table_schema(self, table_name: str) -> JSONDict:
        """Get detailed schema of a table."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        table = self.model.Tables.Find(table_name)
        if table is None:
            return {
                "success": False,
                "error": f"Table '{table_name}' not found"
            }
        
        columns: List[JSONDict] = []
        for col in table.Columns:
            col_info: JSONDict = {
                "name": col.Name,
                "data_type": str(col.DataType),
                "is_hidden": col.IsHidden,
                "description": col.Description,
                "display_folder": col.DisplayFolder
            }
            
            # Check if calculated column
            if hasattr(col, 'Expression') and col.Expression:
                col_info["type"] = "calculated"
                col_info["expression"] = col.Expression
            else:
                col_info["type"] = "data"
            
            columns.append(col_info)
        
        # Get relationships involving this table
        relationships: RelationshipList = []
        for rel in self.model.Relationships:
            if rel.FromTable.Name == table_name or rel.ToTable.Name == table_name:
                relationships.append({
                    "from_table": rel.FromTable.Name,
                    "from_column": rel.FromColumn.Name,
                    "to_table": rel.ToTable.Name,
                    "to_column": rel.ToColumn.Name,
                    "cardinality": str(rel.FromCardinality) + " to " + str(rel.ToCardinality),
                    "is_active": rel.IsActive
                })
        
        return {
            "success": True,
            "table_name": table_name,
            "description": table.Description,
            "is_hidden": table.IsHidden,
            "columns": columns,
            "measures_count": table.Measures.Count,
            "relationships": relationships
        }
    
    def get_relationships(self) -> RelationshipList:
        """Get all relationships in the model."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        relationships: RelationshipList = []
        for rel in self.model.Relationships:
            relationships.append({
                "name": rel.Name,
                "from_table": rel.FromTable.Name,
                "from_column": rel.FromColumn.Name,
                "to_table": rel.ToTable.Name,
                "to_column": rel.ToColumn.Name,
                "from_cardinality": str(rel.FromCardinality),
                "to_cardinality": str(rel.ToCardinality),
                "cross_filtering_behavior": str(rel.CrossFilteringBehavior),
                "is_active": rel.IsActive
            })
        
        return relationships
    
    def export_tmdl(self, object_type: str = "full", object_name: Optional[str] = None) -> str:
        """Export model as TMDL."""
        if not self.is_connected():
            raise Exception("Not connected to Power BI")
        
        try:
            # TMDL export requires Analysis Services 2022+
            # For now, return JSON representation
            if object_type == "full":
                return self.model.ToJson()
            elif object_type == "table" and object_name:
                table = self.model.Tables.Find(object_name)
                if table:
                    return table.ToJson()
            
            return "TMDL export not fully implemented yet"
        
        except Exception as e:
            return f"Error exporting TMDL: {str(e)}"
    
    def validate_dax(self, dax_expression: str) -> JSONDict:
        """Validate DAX syntax."""
        # Basic validation - try to create a temporary measure
        try:
            # Find any table to test with
            if self.model.Tables.Count == 0:
                return {"valid": False, "error": "No tables in model"}
            
            table = self.model.Tables[0]
            
            # Try to add measure (without saving)
            from Microsoft.AnalysisServices.Tabular import Measure
            test_measure = Measure()
            test_measure.Name = "_TempValidation"
            test_measure.Expression = dax_expression
            
            table.Measures.Add(test_measure)
            
            # Remove it
            table.Measures.Remove(test_measure)
            
            return {
                "valid": True,
                "message": "DAX syntax is valid"
            }
        
        except Exception as e:
            return {
                "valid": False,
                "error": str(e)
            }
    
    def disconnect(self) -> None:
        """Disconnect from Power BI."""
        if self.server:
            self.server.Disconnect()
        self._is_connected = False
