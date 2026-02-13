"""
Code boilerplate generator for common patterns.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class BoilerplateOptions:
    """Options for generating boilerplate code."""
    class_name: str
    base_class: Optional[str] = None
    methods: Optional[List[str]] = None
    docstring: bool = True
    type_hints: bool = True
    imports: Optional[List[str]] = None


class BoilerplateGenerator:
    """
    Generates code templates and boilerplate.
    
    All operations are read-only (generates code strings, doesn't write files).
    """
    
    def generate_class(self, options: BoilerplateOptions) -> str:
        """
        Generate a Python class boilerplate.
        
        Args:
            options: Boilerplate generation options
            
        Returns:
            Generated class code as string
        """
        lines = []
        
        # Add imports if specified
        if options.imports:
            for imp in options.imports:
                lines.append(f"from {imp}")
            lines.append("")
        
        # Class definition
        if options.base_class:
            class_def = f"class {options.class_name}({options.base_class}):"
        else:
            class_def = f"class {options.class_name}:"
        lines.append(class_def)
        
        # Docstring
        if options.docstring:
            lines.append(f'    """{options.class_name} class."""')
            lines.append("")
        
        # Methods
        if options.methods:
            for method_name in options.methods:
                method_code = self._generate_method(
                    method_name,
                    type_hints=options.type_hints,
                    docstring=options.docstring
                )
                lines.append(method_code)
                lines.append("")
        else:
            # Default __init__ method
            init_method = self._generate_method(
                "__init__",
                type_hints=options.type_hints,
                docstring=options.docstring
            )
            lines.append(init_method)
        
        return "\n".join(lines)
    
    def _generate_method(self, method_name: str, type_hints: bool = True, docstring: bool = True) -> str:
        """
        Generate a method boilerplate.
        
        Args:
            method_name: Name of the method
            type_hints: Whether to include type hints
            docstring: Whether to include docstring
            
        Returns:
            Generated method code
        """
        lines = []
        
        # Method signature
        if method_name == "__init__":
            if type_hints:
                signature = "    def __init__(self) -> None:"
            else:
                signature = "    def __init__(self):"
        else:
            if type_hints:
                signature = f"    def {method_name}(self) -> None:"
            else:
                signature = f"    def {method_name}(self):"
        
        lines.append(signature)
        
        # Docstring
        if docstring:
            if method_name == "__init__":
                lines.append('        """Initialize the instance."""')
            else:
                lines.append(f'        """{method_name} method."""')
        
        # Method body
        lines.append("        pass")
        
        return "\n".join(lines)
    
    def generate_function(self, function_name: str, parameters: Optional[List[str]] = None,
                         return_type: Optional[str] = None, docstring: bool = True,
                         type_hints: bool = True) -> str:
        """
        Generate a function boilerplate.
        
        Args:
            function_name: Name of the function
            parameters: List of parameter names
            return_type: Return type annotation
            docstring: Whether to include docstring
            type_hints: Whether to include type hints
            
        Returns:
            Generated function code
        """
        lines = []
        
        # Build signature
        if parameters:
            params_str = ", ".join(parameters)
        else:
            params_str = ""
        
        if type_hints and return_type:
            signature = f"def {function_name}({params_str}) -> {return_type}:"
        elif type_hints:
            signature = f"def {function_name}({params_str}) -> None:"
        else:
            signature = f"def {function_name}({params_str}):"
        
        lines.append(signature)
        
        # Docstring
        if docstring:
            lines.append(f'    """{function_name} function."""')
        
        # Function body
        lines.append("    pass")
        
        return "\n".join(lines)
    
    def generate_module(self, module_name: str, imports: Optional[List[str]] = None,
                       classes: Optional[List[str]] = None, functions: Optional[List[str]] = None,
                       docstring: bool = True) -> str:
        """
        Generate a module boilerplate.
        
        Args:
            module_name: Name of the module
            imports: List of import statements
            classes: List of class names
            functions: List of function names
            docstring: Whether to include module docstring
            
        Returns:
            Generated module code
        """
        lines = []
        
        # Module docstring
        if docstring:
            lines.append(f'"""')
            lines.append(f"{module_name} module.")
            lines.append('"""')
            lines.append("")
        
        # Imports
        if imports:
            for imp in imports:
                lines.append(f"from {imp}")
            lines.append("")
        
        # Classes
        if classes:
            for class_name in classes:
                options = BoilerplateOptions(class_name=class_name, docstring=docstring)
                class_code = self.generate_class(options)
                lines.append(class_code)
                lines.append("")
        
        # Functions
        if functions:
            for func_name in functions:
                func_code = self.generate_function(func_name, docstring=docstring)
                lines.append(func_code)
                lines.append("")
        
        return "\n".join(lines).rstrip()

