"""
Knowledge Base Bridge
Syncs the HTML app's localStorage knowledge base to the MCP server's JSON format
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union, cast

PathLike = Union[str, os.PathLike[str]]
MeasureRecord = Dict[str, Any]
KnowledgeBase = Dict[str, List[MeasureRecord]]
TagList = List[str]

__all__: list[str] = [
    "KnowledgeBaseBridge",
    "KnowledgeBase",
    "MeasureRecord",
    "TagList",
]


class KnowledgeBaseBridge:
    def __init__(self, mcp_knowledge_path: Optional[PathLike] = None) -> None:
        """
        Initialize the bridge.
        
        Args:
            mcp_knowledge_path: Path to MCP server's knowledge base JSON file
                               Default: ~/Documents/dax_knowledge_base.json
        """
        if mcp_knowledge_path is None:
            self.mcp_path: Path = Path.home() / "Documents" / "dax_knowledge_base.json"
        else:
            self.mcp_path = Path(mcp_knowledge_path)
        
        self.ensure_knowledge_base_exists()
    
    def ensure_knowledge_base_exists(self) -> None:
        """Create empty knowledge base if it doesn't exist."""
        if not self.mcp_path.exists():
            self.mcp_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.mcp_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "measures": [],
                    "patterns": [],
                    "best_practices": []
                }, f, indent=2)
            print(f"Created new knowledge base at: {self.mcp_path}")
    
    def load_knowledge_base(self) -> KnowledgeBase:
        """Load the current knowledge base."""
        with open(self.mcp_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cast(KnowledgeBase, data)
    
    def save_knowledge_base(self, knowledge_base: KnowledgeBase) -> None:
        """Save the knowledge base."""
        with open(self.mcp_path, 'w', encoding='utf-8') as f:
            json.dump(knowledge_base, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved to: {self.mcp_path}")
    
    def add_measure(
        self,
        name: str,
        dax: str,
        description: str = "",
        tags: Optional[TagList] = None,
        project: str = "",
        table: str = "",
        **kwargs: Any,
    ) -> bool:
        """
        Add a single measure to the knowledge base.
        
        Args:
            name: Measure name
            dax: DAX expression
            description: What the measure does
            tags: List of tags
            project: Project name
            table: Table name
            **kwargs: Additional fields (displayFolder, etc.)
        """
        kb: KnowledgeBase = self.load_knowledge_base()
        
        measure = {
            "name": name,
            "dax": dax,
            "description": description,
            "tags": tags or [],
            "project": project,
            "table": table,
            "created_date": datetime.now().isoformat(),
            **kwargs
        }
        
        # Check for duplicates
        existing_names = [m.get("name") for m in kb["measures"]]
        if name in existing_names:
            print(f"⚠️  Measure '{name}' already exists. Skipping.")
            return False
        
        kb["measures"].append(measure)
        self.save_knowledge_base(kb)
        return True
    
    def bulk_add_measures(
        self,
        measures_text: str,
        project: str = "",
        table: str = "",
        default_tags: Optional[TagList] = None,
    ) -> int:
        """
        Bulk add measures from text.
        
        Args:
            measures_text: Text with one measure per line in format "Name = DAX"
            project: Default project name
            table: Default table name
            default_tags: List of default tags to apply
        
        Returns:
            Number of measures added
        """
        kb: KnowledgeBase = self.load_knowledge_base()
        existing_names: List[Optional[str]] = [m.get("name") for m in kb["measures"]]
        
        lines = measures_text.strip().split('\n')
        added = 0
        skipped = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Parse "Name = Expression" format
            if '=' in line:
                parts = line.split('=', 1)
                name = parts[0].strip()
                dax = parts[1].strip()
                
                if name in existing_names:
                    print(f"⚠️  Skipping duplicate: {name}")
                    skipped += 1
                    continue
                
                # Auto-generate tags
                auto_tags = self._generate_smart_tags(name, dax)
                base_tags: TagList = list(default_tags or [])
                all_tags = list(set(base_tags + auto_tags))
                
                measure = {
                    "name": name,
                    "dax": dax,
                    "description": f"Auto-imported from bulk paste",
                    "tags": all_tags,
                    "project": project or "Bulk Import",
                    "table": table or "_Measures",
                    "created_date": datetime.now().isoformat()
                }
                
                kb["measures"].append(measure)
                existing_names.append(name)
                added += 1
                print(f"✅ Added: {name}")
        
        self.save_knowledge_base(kb)
        print(f"\n📊 Summary: Added {added}, Skipped {skipped}")
        return added
    
    def import_from_model_view_csv(
        self,
        csv_text: str,
        project: str = "",
        additional_tags: Optional[TagList] = None,
    ) -> int:
        """
        Import from Power BI Model View export (TSV/CSV format).
        
        Args:
            csv_text: The full TSV/CSV text from Model View
            project: Project name for these measures
            additional_tags: Additional tags to apply to all measures
        
        Returns:
            Number of measures imported
        """
        lines = csv_text.strip().split('\n')
        if len(lines) < 2:
            print("❌ No data found")
            return 0
        
        # Parse header
        headers = lines[0].split('\t')
        name_idx = headers.index('Name') if 'Name' in headers else -1
        expr_idx = headers.index('Expression') if 'Expression' in headers else -1
        desc_idx = headers.index('Description') if 'Description' in headers else -1
        table_idx = headers.index('Table') if 'Table' in headers else -1
        folder_idx = headers.index('DisplayFolder') if 'DisplayFolder' in headers else -1
        
        if name_idx == -1 or expr_idx == -1:
            print("❌ Invalid format: Missing Name or Expression columns")
            return 0
        
        kb: KnowledgeBase = self.load_knowledge_base()
        existing_names: List[Optional[str]] = [m.get("name") for m in kb["measures"]]
        added = 0
        
        for i, line in enumerate(lines[1:], 1):
            cols = line.split('\t')
            
            try:
                name = cols[name_idx].strip()
                expression = cols[expr_idx].strip()
                
                if not name or not expression:
                    continue
                
                if name in existing_names:
                    print(f"⚠️  Skipping duplicate: {name}")
                    continue
                
                # Clean DAX (remove outer quotes if present)
                if expression.startswith('"') and expression.endswith('"'):
                    expression = expression[1:-1]
                expression = expression.replace('""', '"')
                
                # Get metadata
                description = cols[desc_idx].strip() if desc_idx >= 0 and len(cols) > desc_idx else ""
                table = cols[table_idx].strip() if table_idx >= 0 and len(cols) > table_idx else "_Measures"
                display_folder = cols[folder_idx].strip() if folder_idx >= 0 and len(cols) > folder_idx else ""
                
                # Generate smart tags
                auto_tags = self._generate_smart_tags(name, expression, description)
                if table and table != "_Measures":
                    auto_tags.append(table.lower())
                if display_folder:
                    auto_tags.append(display_folder.lower().replace(' ', '-'))
                
                extra_tags: TagList = list(additional_tags or [])
                all_tags = list(set(auto_tags + extra_tags))
                
                measure = {
                    "name": name,
                    "dax": expression,
                    "description": description or f"Imported from {table}",
                    "tags": all_tags,
                    "project": project or "Model View Import",
                    "table": table,
                    "displayFolder": display_folder,
                    "created_date": datetime.now().isoformat()
                }
                
                kb["measures"].append(measure)
                existing_names.append(name)
                added += 1
                
                if added % 10 == 0:
                    print(f"✅ Imported {added} measures...")
            
            except Exception as e:
                print(f"⚠️  Error on line {i}: {e}")
                continue
        
        self.save_knowledge_base(kb)
        print(f"\n🎉 Total imported: {added} measures")
        return added
    
    def _generate_smart_tags(
        self,
        name: str,
        dax: str,
        description: str = "",
    ) -> TagList:
        """Generate smart tags based on DAX patterns."""
        tags: TagList = ["imported"]
        text = f"{name} {dax} {description}".lower()
        
        # DAX functions
        if 'sum(' in text:
            tags.extend(['sum', 'aggregation'])
        if 'calculate(' in text:
            tags.extend(['calculate', 'context'])
        if any(x in text for x in ['totalytd', 'totalqtd', 'totalmtd']):
            tags.extend(['time-intelligence', 'ytd'])
        if 'sameperiodlastyear' in text:
            tags.extend(['time-intelligence', 'comparison'])
        if 'divide(' in text:
            tags.extend(['division', 'ratio'])
        if any(x in text for x in ['rankx', 'topn']):
            tags.append('ranking')
        if 'filter(' in text:
            tags.append('filter')
        if any(x in text for x in ['datesbetween', 'eomonth']):
            tags.append('date-functions')
        if 'var ' in text:
            tags.append('variables')
        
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
        if any(x in text for x in ['plan', 'target']):
            tags.append('planning')
        if any(x in text for x in ['ytd', 'cy', 'py']):
            tags.append('period-comparison')
        
        # Measure types
        if '.sum' in name.lower() or 'sum(' in text:
            tags.append('sum-measure')
        if '.count' in name.lower():
            tags.append('count-measure')
        if any(x in name.lower() for x in ['.%', 'percent']) or 'divide(' in text:
            tags.extend(['percentage', 'ratio'])
        if '.diff' in name.lower():
            tags.extend(['difference', 'variance'])
        if 'color' in name.lower():
            tags.append('formatting')
        
        return list(set(tags))
    
    def search_measures(self, query: str) -> List[MeasureRecord]:
        """Search measures in the knowledge base."""
        kb: KnowledgeBase = self.load_knowledge_base()
        query_lower = query.lower()
        
        results: List[MeasureRecord] = []
        for measure in kb["measures"]:
            searchable = f"{measure['name']} {measure['dax']} {measure['description']} {' '.join(measure.get('tags', []))}".lower()
            if query_lower in searchable:
                results.append(measure)
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the knowledge base."""
        kb: KnowledgeBase = self.load_knowledge_base()
        
        total_measures = len(kb["measures"])
        projects = set(m.get("project", "") for m in kb["measures"] if m.get("project"))
        all_tags: TagList = []
        for m in kb["measures"]:
            all_tags.extend(m.get("tags", []))
        unique_tags = set(all_tags)
        
        return {
            "total_measures": total_measures,
            "total_projects": len(projects),
            "total_tags": len(unique_tags),
            "projects": list(projects),
            "top_tags": self._get_top_tags(all_tags, 10)
        }
    
    def _get_top_tags(self, tags: Sequence[str], n: int = 10) -> List[Tuple[str, int]]:
        """Get top N most used tags."""
        from collections import Counter
        return Counter(tags).most_common(n)
    
    def print_stats(self) -> None:
        """Print knowledge base statistics."""
        stats = self.get_stats()
        print("\n📊 Knowledge Base Statistics")
        print("=" * 50)
        print(f"Total Measures: {stats['total_measures']}")
        print(f"Total Projects: {stats['total_projects']}")
        print(f"Unique Tags: {stats['total_tags']}")
        print("\nTop Tags:")
        for tag, count in stats['top_tags']:
            print(f"  - {tag}: {count}")


# ============================================
# USAGE EXAMPLES
# ============================================

if __name__ == "__main__":
    # Initialize the bridge
    bridge = KnowledgeBaseBridge()
    
    print("DAX Knowledge Base Bridge\n")
    
    # Example 1: Add a single measure
    print("Example 1: Add single measure")
    bridge.add_measure(
        name="Total Sales",
        dax="SUM(Sales[Amount])",
        description="Calculate total sales amount",
        tags=["sales", "basic"],
        project="Sales Dashboard 2024",
        table="Sales"
    )
    
    # Example 2: Bulk add from text
    print("\nExample 2: Bulk add measures")
    bulk_text = """
        Total Revenue = SUM(Sales[Revenue])
        Sales YTD = TOTALYTD([Total Sales], Date[Date])
        Profit Margin = DIVIDE([Profit], [Revenue])
        Customer Count = DISTINCTCOUNT(Sales[CustomerID])
        """
    bridge.bulk_add_measures(
        bulk_text,
        project="Q4 Dashboard",
        table="_Measures",
        default_tags=["imported", "2024"]
    )
    
    # Example 3: Import from Model View CSV
    # (Paste your actual Model View export here)
    print("\nExample 3: Import from Model View")
    # csv_text = """<paste your model view export here>"""
    # bridge.import_from_model_view_csv(csv_text, project="Production Model")
    
    # Show statistics
    bridge.print_stats()
    
    # Search example
    print("\nSearching for 'sales' measures:")
    results = bridge.search_measures("sales")
    for r in results[:3]:
        print(f"  - {r['name']}")
