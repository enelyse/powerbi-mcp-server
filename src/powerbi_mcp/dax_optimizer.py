"""
DAX Optimizer
Analyzes DAX expressions and suggests optimizations
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

Rule = Dict[str, Any]
Issue = Dict[str, Any]
OptimizationResult = Dict[str, Any]
StructureAnalysis = Dict[str, Any]
ComplexityAnalysis = Dict[str, Any]


class DAXOptimizer:
    """Analyzes and optimizes DAX expressions."""
    
    def __init__(self) -> None:
        self.optimization_rules: List[Rule] = self._initialize_rules()
    
    def _initialize_rules(self) -> List[Rule]:
        """Initialize DAX optimization rules."""
        return [
            {
                "name": "FILTER vs CALCULATETABLE",
                "pattern": r"FILTER\s*\(\s*ALL\s*\(",
                "severity": "medium",
                "description": "Using FILTER(ALL(...)) can be replaced with CALCULATETABLE for better performance",
                "suggestion": "Replace FILTER(ALL(Table), condition) with CALCULATETABLE(Table, condition)"
            },
            {
                "name": "Avoid iterators in aggregations",
                "pattern": r"SUMX\s*\(\s*\w+\s*,\s*\w+\[[\w\s]+\]\s*\)",
                "severity": "low",
                "description": "SUMX iterating over a single column can often be replaced with SUM",
                "suggestion": "If iterating over a single column without transformation, use SUM instead of SUMX"
            },
            {
                "name": "CALCULATE redundancy",
                "pattern": r"CALCULATE\s*\(\s*CALCULATE\s*\(",
                "severity": "high",
                "description": "Nested CALCULATE functions are redundant",
                "suggestion": "Remove nested CALCULATE and merge filters into a single CALCULATE"
            },
            {
                "name": "ALL vs REMOVEFILTERS",
                "pattern": r"ALL\s*\(\s*\w+\[[\w\s]+\]\s*\)",
                "severity": "low",
                "description": "REMOVEFILTERS is more explicit and may be clearer",
                "suggestion": "Consider using REMOVEFILTERS instead of ALL for clarity"
            },
            {
                "name": "VALUES in iterator context",
                "pattern": r"SUMX\s*\(\s*VALUES\s*\(",
                "severity": "medium",
                "description": "Using VALUES in an iterator can be slower than using the table directly",
                "suggestion": "Consider if you can iterate over the table directly instead of VALUES"
            },
            {
                "name": "Context transition awareness",
                "pattern": r"FILTER\s*\(\s*\w+\s*,\s*CALCULATE\s*\(",
                "severity": "high",
                "description": "CALCULATE inside FILTER causes row context to filter context transition for each row",
                "suggestion": "This is very expensive. Try to restructure to avoid iterator with CALCULATE"
            },
            {
                "name": "Variable usage",
                "pattern": r"(?!VAR\s)",
                "severity": "info",
                "description": "Complex expressions benefit from variables",
                "suggestion": "Use VAR to store complex calculations that are used multiple times"
            },
            {
            "name": "Division operator without error handling",
            "pattern": r"\]\s*/\s*\[",
            "severity": "high",
            "description": "Division operator (/) can cause divide by zero errors",
            "suggestion": "Use DIVIDE function which handles division by zero gracefully"
            }
        ]
    
    def optimize(self, dax_expression: str, context: Optional[str] = None) -> OptimizationResult:
        """
        Analyze DAX expression and suggest optimizations.
        
        Args:
            dax_expression: The DAX code to analyze
            context: Optional context about the measure (cardinality, purpose, etc.)
        
        Returns:
            Dictionary with analysis and suggestions
        """
        # Clean the expression
        cleaned_dax: str = self._clean_dax(dax_expression)
        
        # Find issues
        issues: List[Issue] = self._analyze_patterns(cleaned_dax)
        
        # Additional analysis
        complexity: ComplexityAnalysis = self._assess_complexity(cleaned_dax)
        structure: StructureAnalysis = self._analyze_structure(cleaned_dax)
        
        # Generate optimized version if possible
        optimized: Optional[str] = self._generate_optimized_version(cleaned_dax, issues)
        
        return {
            "original": dax_expression,
            "complexity": complexity,
            "structure": structure,
            "issues": issues,
            "suggestions": self._generate_suggestions(issues, complexity, structure),
            "optimized_version": optimized,
            "context_notes": self._context_specific_advice(context) if context else None
        }
    
    def _clean_dax(self, dax: str) -> str:
        """Clean DAX expression for analysis."""
        # Remove extra whitespace
        dax = re.sub(r'\s+', ' ', dax)
        return dax.strip()
    
    def _analyze_patterns(self, dax: str) -> List[Issue]:
        """Check DAX against known patterns."""
        issues: List[Issue] = []
        
        for rule in self.optimization_rules:
            if rule["name"] == "Variable usage":
                # Special handling for variable check
                if "VAR" not in dax.upper() and len(dax) > 100:
                    issues.append({
                        "severity": rule["severity"],
                        "description": rule["description"],
                        "suggestion": rule["suggestion"],
                        "rule": rule["name"]
                    })
            elif re.search(rule["pattern"], dax, re.IGNORECASE):
                issues.append({
                    "severity": rule["severity"],
                    "description": rule["description"],
                    "suggestion": rule["suggestion"],
                    "rule": rule["name"]
                })
        
        return issues
    
    def _assess_complexity(self, dax: str) -> ComplexityAnalysis:
        """Assess the complexity of the DAX expression."""
        # Count various elements
        calculate_count = len(re.findall(r'\bCALCULATE\b', dax, re.IGNORECASE))
        filter_count = len(re.findall(r'\bFILTER\b', dax, re.IGNORECASE))
        iterator_count = len(re.findall(r'\b(SUMX|AVERAGEX|COUNTX|MINX|MAXX)\b', dax, re.IGNORECASE))
        var_count = len(re.findall(r'\bVAR\b', dax, re.IGNORECASE))
        
        # Nesting level (simplified)
        max_nesting = self._calculate_nesting_depth(dax)
        
        # Overall complexity score
        complexity_score = (
            calculate_count * 2 +
            filter_count * 3 +
            iterator_count * 4 +
            max_nesting * 5 -
            var_count * 1  # Variables reduce complexity
        )
        
        if complexity_score < 10:
            complexity_level = "low"
        elif complexity_score < 25:
            complexity_level = "medium"
        else:
            complexity_level = "high"
        
        return {
            "score": complexity_score,
            "level": complexity_level,
            "calculate_count": calculate_count,
            "filter_count": filter_count,
            "iterator_count": iterator_count,
            "variable_count": var_count,
            "max_nesting_depth": max_nesting
        }
    
    def _calculate_nesting_depth(self, dax: str) -> int:
        """Calculate maximum nesting depth of parentheses."""
        max_depth = 0
        current_depth = 0
        
        for char in dax:
            if char == '(':
                current_depth += 1
                max_depth = max(max_depth, current_depth)
            elif char == ')':
                current_depth -= 1
        
        return max_depth
    
    def _analyze_structure(self, dax: str) -> StructureAnalysis:
        """Analyze the structure of the DAX expression."""
        # Check for common patterns
        has_variables = 'VAR' in dax.upper()
        has_calculate = 'CALCULATE' in dax.upper()
        has_filter = 'FILTER' in dax.upper()
        has_iterator = bool(re.search(r'\b(SUMX|AVERAGEX|COUNTX|MINX|MAXX)\b', dax, re.IGNORECASE))
        has_time_intelligence = bool(re.search(r'\b(DATEADD|SAMEPERIODLASTYEAR|TOTALYTD|DATESYTD)\b', dax, re.IGNORECASE))
        
        # Identify main function
        main_function = self._identify_main_function(dax)
        
        return {
            "has_variables": has_variables,
            "has_calculate": has_calculate,
            "has_filter": has_filter,
            "has_iterator": has_iterator,
            "has_time_intelligence": has_time_intelligence,
            "main_function": main_function,
            "estimated_type": self._estimate_measure_type(dax)
        }
    
    def _identify_main_function(self, dax: str) -> Optional[str]:
        """Identify the main/outermost function."""
        dax_upper = dax.upper().strip()
        
        # Common main functions
        main_functions = ['CALCULATE', 'SUM', 'SUMX', 'AVERAGE', 'AVERAGEX', 
                         'COUNT', 'COUNTX', 'DIVIDE', 'IF', 'SWITCH']
        
        for func in main_functions:
            if dax_upper.startswith(func):
                return func
        
        return None
    
    def _estimate_measure_type(self, dax: str) -> str:
        """Estimate what type of measure this is."""
        dax_upper = dax.upper()
        
        if any(func in dax_upper for func in ['DATEADD', 'SAMEPERIODLASTYEAR', 'TOTALYTD']):
            return "time_intelligence"
        elif any(func in dax_upper for func in ['DIVIDE', 'AVERAGE']):
            return "ratio_or_average"
        elif 'SUMX' in dax_upper or 'COUNTX' in dax_upper:
            return "iterator_aggregation"
        elif 'CALCULATE' in dax_upper:
            return "context_modified_aggregation"
        elif any(func in dax_upper for func in ['SUM', 'COUNT', 'MIN', 'MAX']):
            return "simple_aggregation"
        else:
            return "complex_or_calculated"
    
    def _generate_suggestions(
        self,
        issues: List[Issue],
        complexity: ComplexityAnalysis,
        structure: StructureAnalysis,
    ) -> List[str]:
        """Generate actionable suggestions."""
        suggestions: List[str] = []
        
        # Add issue-based suggestions
        for issue in issues:
            if issue["severity"] in ["high", "medium"]:
                suggestions.append(f"⚠️ {issue['suggestion']}")
        
        # Complexity-based suggestions
        if complexity["level"] == "high":
            suggestions.append("📊 Consider breaking this into multiple measures for maintainability")
        
        if complexity["iterator_count"] > 2:
            suggestions.append("🔄 Multiple iterators detected. Review if all are necessary")
        
        if complexity["filter_count"] > 3:
            suggestions.append("🔍 Many FILTER functions. Consider if some can be replaced with CALCULATETABLE")
        
        if not structure["has_variables"] and complexity["score"] > 15:
            suggestions.append("💡 Use VAR to store intermediate calculations and improve readability")
        
        # Best practices
        if structure["has_iterator"] and structure["has_calculate"]:
            suggestions.append("⚡ Review if CALCULATE inside iterators is necessary (performance impact)")
        
        return suggestions if suggestions else ["✅ No major optimization opportunities detected"]
    
    def _generate_optimized_version(self, dax: str, issues: List[Issue]) -> Optional[str]:
        """Attempt to generate an optimized version."""
        # This is a simplified version - in practice, this would be much more sophisticated
        optimized: str = dax
        
        # Apply simple transformations based on issues
        for issue in issues:
            if issue["rule"] == "FILTER vs CALCULATETABLE":
                # Simple replacement (this is illustrative)
                optimized = re.sub(
                    r'FILTER\s*\(\s*ALL\s*\(([^)]+)\)\s*,\s*([^)]+)\)',
                    r'CALCULATETABLE(\1, \2)',
                    optimized,
                    flags=re.IGNORECASE
                )
        
        return optimized if optimized != dax else None
    
    def _context_specific_advice(self, context: str) -> List[str]:
        """Provide context-specific advice."""
        advice: List[str] = []
        context_lower = context.lower()
        
        if "high cardinality" in context_lower:
            advice.append("For high cardinality tables, avoid iterators when possible")
            advice.append("Consider using aggregations in calculated columns instead")
        
        if "slow" in context_lower or "performance" in context_lower:
            advice.append("Use DAX Studio to analyze the query plan")
            advice.append("Check if calculated columns could replace measures")
            advice.append("Review if aggregations or user hierarchies could help")
        
        if "time intelligence" in context_lower:
            advice.append("Ensure your date table is marked as a date table")
            advice.append("Use built-in time intelligence functions when possible")
        
        return advice


# Example usage and testing
if __name__ == "__main__":
    optimizer = DAXOptimizer()
    
    # Test with a sample DAX expression
    test_dax = """
    CALCULATE(
        SUM(Sales[Amount]),
        FILTER(
            ALL(Product[Category]),
            Product[Category] = "Electronics"
        )
    )
    """
    
    result = optimizer.optimize(test_dax, "This measure is slow on large datasets")
    
    print("Optimization Analysis:")
    print(f"Complexity: {result['complexity']['level']}")
    print(f"\nIssues found: {len(result['issues'])}")
    for issue in result['issues']:
        print(f"  - {issue['description']}")
    
    print(f"\nSuggestions:")
    for suggestion in result['suggestions']:
        print(f"  {suggestion}")
