"""
Export Power BI Measures to Knowledge Base
Connects to running Power BI Desktop and exports all measures with auto-tagging
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence

from .knowledge_bridge import KnowledgeBase, KnowledgeBaseBridge, TagList
from .powerbi_connector import PowerBIConnector

ExportResult = Dict[str, Any]


class MeasureExporter:
    def __init__(self) -> None:
        self.connector: PowerBIConnector = PowerBIConnector()
        self.bridge: KnowledgeBaseBridge = KnowledgeBaseBridge()
    
    def export_all_measures(self, project_name: Optional[str] = None) -> ExportResult:
        """
        Connect to Power BI and export all measures to knowledge base.
        
        Args:
            project_name: Optional name for the project. If None, uses model name.
        
        Returns:
            dict with export results
        """
        print("🔌 Connecting to Power BI Desktop...")
        
        # Connect to Power BI
        result: Dict[str, Any] = self.connector.connect()
        
        if not result["success"]:
            print(f"❌ Connection failed: {result['error']}")
            print("\n💡 Make sure:")
            print("   1. Power BI Desktop is running")
            print("   2. A .pbix file is open")
            print("   3. XMLA endpoint is enabled (Options > Preview Features)")
            return {"success": False, "error": result["error"]}
        
        print(f"✅ Connected to: {result['model_name']}")
        print(f"   Tables: {result['tables_count']}")
        print(f"   Measures: {result['measures_count']}")
        
        # Use model name as project if not specified
        if not project_name:
            project_name = result['model_name']
        
        print(f"\n📊 Exporting measures to knowledge base...")
        print(f"   Project: {project_name}")
        
        # Get all measures
        measures: List[Dict[str, Any]] = self.connector.list_measures()
        
        if not measures:
            print("⚠️  No measures found in model")
            return {"success": True, "exported": 0}
        
        # Load existing knowledge base to check duplicates
        kb: KnowledgeBase = self.bridge.load_knowledge_base()
        existing_names: List[Optional[str]] = [m.get("name") for m in kb["measures"]]
        
        # Export each measure
        exported = 0
        skipped = 0
        updated = 0
        
        for measure in measures:
            name = measure["name"]
            dax = measure["expression"]
            table = measure["table"]
            description = measure.get("description", "")
            display_folder = measure.get("display_folder", "")
            format_string = measure.get("format_string", "")
            
            # Generate smart tags
            auto_tags = self._generate_smart_tags(name, dax, description, table, display_folder)
            
            # Check if already exists
            if name in existing_names:
                print(f"⚠️  Skipping duplicate: {name}")
                skipped += 1
                continue
            
            # Create measure entry
            measure_entry: Dict[str, Any] = {
                "name": name,
                "dax": dax,
                "description": description or f"Measure from {table} table",
                "tags": auto_tags,
                "project": project_name,
                "table": table,
                "displayFolder": display_folder,
                "formatString": format_string,
                "created_date": datetime.now().isoformat(),
                "source": "power_bi_export"
            }
            
            kb["measures"].append(measure_entry)
            existing_names.append(name)
            exported += 1
            
            if exported % 10 == 0:
                print(f"   ✅ Exported {exported} measures...")
        
        # Save knowledge base
        self.bridge.save_knowledge_base(kb)
        
        print(f"\n🎉 Export Complete!")
        print(f"   ✅ Exported: {exported}")
        print(f"   ⚠️  Skipped (duplicates): {skipped}")
        print(f"   📁 Saved to: {self.bridge.mcp_path}")
        
        return {
            "success": True,
            "exported": exported,
            "skipped": skipped,
            "total_measures": len(measures),
            "project": project_name
        }
    
    def export_selected_tables(
        self,
        table_names: Sequence[str],
        project_name: Optional[str] = None,
    ) -> ExportResult:
        """
        Export measures only from specific tables.
        
        Args:
            table_names: List of table names to export from
            project_name: Optional project name
        """
        print("🔌 Connecting to Power BI Desktop...")
        
        result: Dict[str, Any] = self.connector.connect()
        if not result["success"]:
            print(f"❌ Connection failed: {result['error']}")
            return {"success": False, "error": result["error"]}
        
        print(f"✅ Connected to: {result['model_name']}")
        
        if not project_name:
            project_name = result['model_name']
        
        kb: KnowledgeBase = self.bridge.load_knowledge_base()
        existing_names: List[Optional[str]] = [m.get("name") for m in kb["measures"]]
        
        exported = 0
        
        for table_name in table_names:
            print(f"\n📊 Exporting from table: {table_name}")
            measures: List[Dict[str, Any]] = self.connector.list_measures(table_name=table_name)
            
            if not measures:
                print(f"   ⚠️  No measures found in {table_name}")
                continue
            
            for measure in measures:
                name = measure["name"]
                
                if name in existing_names:
                    continue
                
                auto_tags: TagList = self._generate_smart_tags(
                    name, 
                    measure["expression"], 
                    measure.get("description", ""),
                    table_name,
                    measure.get("display_folder", "")
                )
                
                measure_entry: Dict[str, Any] = {
                    "name": name,
                    "dax": measure["expression"],
                    "description": measure.get("description", ""),
                    "tags": auto_tags,
                    "project": project_name,
                    "table": table_name,
                    "displayFolder": measure.get("display_folder", ""),
                    "formatString": measure.get("format_string", ""),
                    "created_date": datetime.now().isoformat(),
                    "source": "power_bi_export"
                }
                
                kb["measures"].append(measure_entry)
                existing_names.append(name)
                exported += 1
            
            print(f"   ✅ Exported {len(measures)} measures from {table_name}")
        
        self.bridge.save_knowledge_base(kb)
        print(f"\n🎉 Total Exported: {exported}")
        
        return {"success": True, "exported": exported}
    
    def _generate_smart_tags(
        self,
        name: str,
        dax: str,
        description: str,
        table: str,
        display_folder: str,
    ) -> TagList:
        """Generate smart tags based on measure properties."""
        tags: TagList = ["power-bi-export"]
        text = f"{name} {dax} {description}".lower()
        
        # Add table as tag if not _Measures
        if table and table != "_Measures":
            tags.append(table.lower().replace(" ", "-"))
        
        # Add display folder as tag
        if display_folder:
            tags.append(display_folder.lower().replace(" ", "-"))
        
        # DAX function detection
        if 'sum(' in text:
            tags.extend(['sum', 'aggregation'])
        if 'calculate(' in text:
            tags.extend(['calculate', 'context'])
        if any(x in text for x in ['totalytd', 'totalqtd', 'totalmtd']):
            tags.extend(['time-intelligence', 'ytd'])
        if 'sameperiodlastyear' in text:
            tags.extend(['time-intelligence', 'comparison', 'py'])
        if 'divide(' in text:
            tags.extend(['division', 'ratio'])
        if any(x in text for x in ['rankx', 'topn']):
            tags.append('ranking')
        if 'filter(' in text:
            tags.append('filter')
        if any(x in text for x in ['datesbetween', 'eomonth', 'today()']):
            tags.append('date-functions')
        if 'var ' in text:
            tags.append('variables')
        if 'switch(' in text:
            tags.append('conditional')
        if any(x in text for x in ['sumx', 'averagex', 'countx']):
            tags.append('iterator')
        
        # Business context
        if any(x in text for x in ['sales', 'revenue']):
            tags.append('sales')
        if 'profit' in text:
            tags.extend(['profit', 'kpi'])
        if 'cost' in text:
            tags.append('cost')
        if 'customer' in text:
            tags.append('customer')
        if 'order' in text:
            tags.append('orders')
        if 'proposal' in text:
            tags.append('proposals')
        if any(x in text for x in ['plan', 'target', 'forecast']):
            tags.append('planning')
        if any(x in text for x in ['ytd', '.cy', '.py', 'current year', 'previous year']):
            tags.append('period-comparison')
        
        # Measure type from name
        if '.sum' in name.lower():
            tags.append('sum-measure')
        if '.count' in name.lower():
            tags.append('count-measure')
        if any(x in name.lower() for x in ['.%', 'percent', '.diff']):
            tags.extend(['percentage', 'ratio'])
        if '.diff' in name.lower():
            tags.extend(['difference', 'variance'])
        if any(x in name.lower() for x in ['color', 'format']):
            tags.append('formatting')
        if '.max' in name.lower() or '.min' in name.lower():
            tags.append('min-max')
        if '.avg' in name.lower() or 'average' in text:
            tags.append('average')
        
        return list(set(tags))
    
    def show_preview(self, limit: int = 10) -> None:
        """Show preview of measures without exporting."""
        print("🔌 Connecting to Power BI Desktop...")
        
        result: Dict[str, Any] = self.connector.connect()
        if not result["success"]:
            print(f"❌ Connection failed: {result['error']}")
            return
        
        print(f"✅ Connected to: {result['model_name']}")
        
        measures: List[Dict[str, Any]] = self.connector.list_measures()
        
        print(f"\n📊 Preview of Measures (showing first {limit}):")
        print("=" * 80)
        
        for i, measure in enumerate(measures[:limit], 1):
            print(f"\n{i}. {measure['name']}")
            print(f"   Table: {measure['table']}")
            if measure.get('display_folder'):
                print(f"   Folder: {measure['display_folder']}")
            print(f"   DAX: {measure['expression'][:100]}...")
            
            tags: TagList = self._generate_smart_tags(
                measure['name'],
                measure['expression'],
                measure.get('description', ''),
                measure['table'],
                measure.get('display_folder', '')
            )
            print(f"   Auto-tags: {', '.join(tags[:8])}")
        
        remaining = max(len(measures) - limit, 0)
        print(f"\n... and {remaining} more measures")
        print(f"\nTotal: {len(measures)} measures")


def main() -> None:
    """Main entry point with interactive menu."""
    exporter = MeasureExporter()
    
    print("=" * 60)
    print("Power BI Measures → Knowledge Base Exporter")
    print("=" * 60)
    print()
    print("Options:")
    print("  1. Preview measures (no export)")
    print("  2. Export ALL measures")
    print("  3. Export from specific tables")
    print("  4. Show knowledge base stats")
    print()
    
    choice: str = input("Choose option (1-4): ").strip()
    
    if choice == "1":
        exporter.show_preview(limit=15)
    
    elif choice == "2":
        project: str = input("Enter project name (or press Enter to use model name): ").strip()
        result: ExportResult = exporter.export_all_measures(project_name=project or None)
        
        if result["success"]:
            print("\n✅ Export successful!")
            exporter.bridge.print_stats()
    
    elif choice == "3":
        tables_input: str = input("Enter table names (comma-separated): ").strip()
        tables: List[str] = [t.strip() for t in tables_input.split(",") if t.strip()]
        project: str = input("Enter project name (or press Enter to use model name): ").strip()
        
        result: ExportResult = exporter.export_selected_tables(tables, project_name=project or None)
        
        if result["success"]:
            print("\n✅ Export successful!")
            exporter.bridge.print_stats()
    
    elif choice == "4":
        exporter.bridge.print_stats()
    
    else:
        print("Invalid option")


if __name__ == "__main__":
    main()
