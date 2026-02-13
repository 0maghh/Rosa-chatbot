"""
Main coding skill module for Rosa with LLM integration.

Provides code explanation, improvement suggestions, boilerplate generation,
and refactoring suggestions using LLM.
"""

from typing import Optional, Dict, Any
from pathlib import Path
from .path_resolver import resolve_path, AmbiguousPathError


class CodingSkill:
    """
    Main coding skill module for Rosa.
    
    All operations are read-only by default.
    """
    
    def __init__(self, base_path: Optional[str] = None, llm_provider: Optional[Any] = None):
        """
        Initialize coding skill.
        
        Args:
            base_path: Base directory for file operations
            llm_provider: Optional LLM provider (auto-detects if None)
        """
        self.base_path = Path(base_path) if base_path else None
        self.llm_provider = llm_provider or self._get_default_llm()
    
    def _get_default_llm(self):
        """Get default LLM provider if available."""
        try:
            from hybrid_agent.llm import OpenAILLM
            llm = OpenAILLM()
            if llm.is_available():
                return llm
        except Exception:
            pass
        return None
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for Rosa."""
        return """You are Rosa, a calm, professional AI coding assistant.
Read ONLY the code provided.
Do not hallucinate.
Provide structured, concise output.
Use bullet points, numbered lists, or code blocks.
No emojis, no filler text."""
    
    def _read_file_content(self, file_path: str) -> str:
        """
        Read file content using path resolver.
        
        Args:
            file_path: User-provided file path
            
        Returns:
            File content as string
        """
        resolved_path = resolve_path(file_path, self.base_path)
        
        # Read file with UTF-8 encoding
        with open(resolved_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def explain_code(self, file_path: str, function_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Explain a Python file or specific function/class using LLM.
        
        Args:
            file_path: Path to the Python file
            function_name: Optional function or class name to explain
            
        Returns:
            Dictionary with explanation details
        """
        try:
            # Resolve path and read file
            code_content = self._read_file_content(file_path)
            
            # Use LLM if available
            if self.llm_provider and self.llm_provider.is_available():
                system_prompt = self._get_system_prompt()
                
                if function_name:
                    user_prompt = f"""Explain the following Python code, focusing on the {function_name} function/class.

Code:
```python
{code_content}
```

Provide a clear, structured explanation using bullet points."""
                else:
                    user_prompt = f"""Explain the following Python code.

Code:
```python
{code_content}
```

Provide a clear, structured explanation using bullet points."""
                
                explanation = self.llm_provider.generate(system_prompt, user_prompt)
                
                return {
                    "success": True,
                    "file_path": file_path,
                    "function_name": function_name,
                    "explanation": explanation,
                    "method": "llm"
                }
            else:
                return {
                    "success": False,
                    "error": "LLM provider not available. Please configure OPENAI_API_KEY.",
                    "explanation": None
                }
                
        except AmbiguousPathError as e:
            return {
                "success": False,
                "error": str(e),
                "explanation": None
            }
        except FileNotFoundError as e:
            return {
                "success": False,
                "error": str(e),
                "explanation": None
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error reading or explaining code: {str(e)}",
                "explanation": None
            }
    
    def suggest_improvements(self, file_path: str) -> Dict[str, Any]:
        """
        Suggest improvements or optimizations for a file using LLM.
        
        Args:
            file_path: Path to the Python file
            
        Returns:
            Dictionary with improvement suggestions
        """
        try:
            # Resolve path and read file
            code_content = self._read_file_content(file_path)
            
            # Use LLM if available
            if self.llm_provider and self.llm_provider.is_available():
                system_prompt = self._get_system_prompt()
                user_prompt = f"""Analyze the following Python code and suggest improvements.

Code:
```python
{code_content}
```

Provide numbered suggestions with priorities (High/Medium/Low).
Focus on: structure, performance, readability, safety."""
                
                suggestions = self.llm_provider.generate(system_prompt, user_prompt)
                
                return {
                    "success": True,
                    "file_path": file_path,
                    "suggestions": suggestions,
                    "method": "llm"
                }
            else:
                return {
                    "success": False,
                    "error": "LLM provider not available. Please configure OPENAI_API_KEY.",
                    "suggestions": None
                }
                
        except AmbiguousPathError as e:
            return {
                "success": False,
                "error": str(e),
                "suggestions": None
            }
        except FileNotFoundError as e:
            return {
                "success": False,
                "error": str(e),
                "suggestions": None
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error reading or analyzing code: {str(e)}",
                "suggestions": None
            }
    
    def generate_boilerplate(self, entity_type: str, name: str) -> Dict[str, Any]:
        """
        Generate boilerplate code using LLM.
        
        Args:
            entity_type: Type of entity ("class", "function", "module")
            name: Name of the entity
            
        Returns:
            Dictionary with generated code
        """
        try:
            # Validate entity type
            valid_types = ["class", "function", "module"]
            if entity_type not in valid_types:
                return {
                    "success": False,
                    "error": f"Invalid entity type: {entity_type}. Supported: {', '.join(valid_types)}",
                    "code": None
                }
            
            # Use LLM if available
            if self.llm_provider and self.llm_provider.is_available():
                system_prompt = self._get_system_prompt()
                user_prompt = f"""Generate Python boilerplate code for a {entity_type} named "{name}".

Requirements:
- Python 3.10+ syntax
- Type hints
- Docstrings
- PEP 8 style
- Example usage if applicable

Output ONLY the code in a code block. No explanations."""
                
                code = self.llm_provider.generate(system_prompt, user_prompt)
                
                # Extract code from markdown code blocks if present
                code = self._extract_code_from_response(code)
                
                return {
                    "success": True,
                    "entity_type": entity_type,
                    "name": name,
                    "code": code,
                    "method": "llm"
                }
            else:
                return {
                    "success": False,
                    "error": "LLM provider not available. Please configure OPENAI_API_KEY.",
                    "code": None
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Error generating boilerplate: {str(e)}",
                "code": None
            }
    
    def refactor_suggestions(self, file_path: str) -> Dict[str, Any]:
        """
        Provide refactoring suggestions for a file using LLM.
        
        Args:
            file_path: Path to the Python file
            
        Returns:
            Dictionary with refactoring suggestions
        """
        try:
            # Resolve path and read file
            code_content = self._read_file_content(file_path)
            
            # Use LLM if available
            if self.llm_provider and self.llm_provider.is_available():
                system_prompt = self._get_system_prompt()
                user_prompt = f"""Analyze the following Python code and provide refactoring suggestions.

Code:
```python
{code_content}
```

Provide numbered refactoring suggestions with priorities (High/Medium/Low).
DO NOT modify behavior - suggest refactors only.
Focus on: naming, structure, complexity, maintainability, Python best practices."""
                
                suggestions = self.llm_provider.generate(system_prompt, user_prompt)
                
                return {
                    "success": True,
                    "file_path": file_path,
                    "suggestions": suggestions,
                    "method": "llm"
                }
            else:
                return {
                    "success": False,
                    "error": "LLM provider not available. Please configure OPENAI_API_KEY.",
                    "suggestions": None
                }
                
        except AmbiguousPathError as e:
            return {
                "success": False,
                "error": str(e),
                "suggestions": None
            }
        except FileNotFoundError as e:
            return {
                "success": False,
                "error": str(e),
                "suggestions": None
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Error reading or analyzing code: {str(e)}",
                "suggestions": None
            }
    
    def _extract_code_from_response(self, response: str) -> str:
        """
        Extract code from LLM response (handles markdown code blocks).
        
        Args:
            response: LLM response string
            
        Returns:
            Extracted code
        """
        import re
        
        # Try to extract from markdown code blocks
        code_block_pattern = r'```(?:python)?\s*\n(.*?)```'
        match = re.search(code_block_pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # If no code block, return as-is
        return response.strip()
