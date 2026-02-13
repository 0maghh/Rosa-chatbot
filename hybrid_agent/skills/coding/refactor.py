"""
Refactoring suggestions module.
"""

import ast
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class RefactoringSuggestion:
    """Represents a refactoring suggestion."""
    type: str  # "naming", "structure", "optimization", "style"
    description: str
    location: Optional[str] = None  # Line number or function/class name
    current_code: Optional[str] = None
    suggested_code: Optional[str] = None
    priority: str = "medium"  # "high", "medium", "low"


class RefactoringAnalyzer:
    """
    Analyzes code and provides refactoring suggestions.
    
    All operations are read-only (suggests changes, doesn't modify files).
    """
    
    def analyze_python(self, code: str, file_path: Optional[str] = None) -> List[RefactoringSuggestion]:
        """
        Analyze Python code and generate refactoring suggestions.
        
        Args:
            code: Python code to analyze
            file_path: Optional file path for context
            
        Returns:
            List of refactoring suggestions
        """
        suggestions = []
        
        try:
            # Parse AST
            tree = ast.parse(code)
            
            # Analyze naming conventions
            suggestions.extend(self._analyze_naming(tree))
            
            # Analyze structure
            suggestions.extend(self._analyze_structure(tree))
            
            # Analyze code patterns
            suggestions.extend(self._analyze_patterns(code))
            
        except SyntaxError as e:
            suggestions.append(RefactoringSuggestion(
                type="structure",
                description=f"Syntax error detected: {str(e)}",
                priority="high"
            ))
        except Exception as e:
            suggestions.append(RefactoringSuggestion(
                type="structure",
                description=f"Error analyzing code: {str(e)}",
                priority="high"
            ))
        
        return suggestions
    
    def _analyze_naming(self, tree: ast.AST) -> List[RefactoringSuggestion]:
        """Analyze naming conventions."""
        suggestions = []
        
        for node in ast.walk(tree):
            # Check class names (should be PascalCase)
            if isinstance(node, ast.ClassDef):
                if not re.match(r'^[A-Z][a-zA-Z0-9]*$', node.name):
                    suggestions.append(RefactoringSuggestion(
                        type="naming",
                        description=f"Class '{node.name}' should use PascalCase naming convention",
                        location=f"class {node.name}",
                        priority="medium"
                    ))
            
            # Check function names (should be snake_case)
            elif isinstance(node, ast.FunctionDef):
                if not re.match(r'^[a-z_][a-z0-9_]*$', node.name):
                    suggestions.append(RefactoringSuggestion(
                        type="naming",
                        description=f"Function '{node.name}' should use snake_case naming convention",
                        location=f"function {node.name}",
                        priority="medium"
                    ))
            
            # Check variable names (should be snake_case)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                if node.id and not re.match(r'^[a-z_][a-z0-9_]*$', node.id) and not node.id.isupper():
                    # Skip if it's a constant (all caps)
                    if not node.id.isupper():
                        suggestions.append(RefactoringSuggestion(
                            type="naming",
                            description=f"Variable '{node.id}' should use snake_case naming convention",
                            location=f"variable {node.id}",
                            priority="low"
                        ))
        
        return suggestions
    
    def _analyze_structure(self, tree: ast.AST) -> List[RefactoringSuggestion]:
        """Analyze code structure."""
        suggestions = []
        
        for node in ast.walk(tree):
            # Check for long functions (more than 50 lines)
            if isinstance(node, ast.FunctionDef):
                if hasattr(node, 'end_lineno') and node.end_lineno:
                    lines = node.end_lineno - node.lineno
                    if lines > 50:
                        suggestions.append(RefactoringSuggestion(
                            type="structure",
                            description=f"Function '{node.name}' is {lines} lines long. Consider breaking it into smaller functions.",
                            location=f"function {node.name}",
                            priority="medium"
                        ))
            
            # Check for deeply nested code
            if isinstance(node, (ast.If, ast.For, ast.While, ast.With)):
                depth = self._get_nesting_depth(node)
                if depth > 4:
                    suggestions.append(RefactoringSuggestion(
                        type="structure",
                        description=f"Deeply nested code detected (depth: {depth}). Consider refactoring to reduce nesting.",
                        priority="medium"
                    ))
        
        return suggestions
    
    def _get_nesting_depth(self, node: ast.AST, current_depth: int = 0) -> int:
        """Calculate nesting depth of a node."""
        max_depth = current_depth
        
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
                depth = self._get_nesting_depth(child, current_depth + 1)
                max_depth = max(max_depth, depth)
        
        return max_depth
    
    def _analyze_patterns(self, code: str) -> List[RefactoringSuggestion]:
        """Analyze code patterns for improvements."""
        suggestions = []
        lines = code.split('\n')
        
        # Check for TODO/FIXME comments
        for i, line in enumerate(lines, 1):
            if 'TODO' in line.upper() or 'FIXME' in line.upper():
                suggestions.append(RefactoringSuggestion(
                    type="optimization",
                    description=f"TODO/FIXME comment found at line {i}: {line.strip()[:50]}",
                    location=f"line {i}",
                    priority="low"
                ))
        
        # Check for print statements (suggest logging)
        for i, line in enumerate(lines, 1):
            if re.match(r'^\s*print\s*\(', line):
                suggestions.append(RefactoringSuggestion(
                    type="style",
                    description=f"Consider using logging instead of print() at line {i}",
                    location=f"line {i}",
                    current_code=line.strip(),
                    suggested_code=line.strip().replace('print', 'logger.info'),
                    priority="low"
                ))
        
        return suggestions
    
    def format_suggestions(self, suggestions: List[RefactoringSuggestion]) -> str:
        """
        Format refactoring suggestions as a readable string.
        
        Args:
            suggestions: List of refactoring suggestions
            
        Returns:
            Formatted string
        """
        if not suggestions:
            return "No refactoring suggestions found."
        
        lines = []
        lines.append("Refactoring Suggestions:")
        lines.append("=" * 60)
        
        # Group by type
        by_type: Dict[str, List[RefactoringSuggestion]] = {}
        for suggestion in suggestions:
            if suggestion.type not in by_type:
                by_type[suggestion.type] = []
            by_type[suggestion.type].append(suggestion)
        
        for refactor_type, type_suggestions in by_type.items():
            lines.append(f"\n{refactor_type.title()} ({len(type_suggestions)}):")
            for suggestion in type_suggestions:
                lines.append(f"  - [{suggestion.priority.upper()}] {suggestion.description}")
                if suggestion.location:
                    lines.append(f"    Location: {suggestion.location}")
                if suggestion.current_code and suggestion.suggested_code:
                    lines.append(f"    Current: {suggestion.current_code}")
                    lines.append(f"    Suggested: {suggestion.suggested_code}")
        
        return "\n".join(lines)

