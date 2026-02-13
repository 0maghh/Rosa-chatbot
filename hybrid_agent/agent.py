"""
Core agent orchestrator that coordinates planning and memory.

INVARIANT: Coding commands always return dicts. Planner is unreachable.
This invariant is enforced by:
- process_input() always returns Dict[str, Any] (never None, never list)
- _handle_coding_command() returns dict for coding intent, None only for non-coding
- Planner import and initialization are completely removed
- No code path can invoke planner logic
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
from .memory import Memory
from .config import IDENTITY


@dataclass
class SessionContext:
    """Stores the current session context."""
    user_input: str
    plan: Optional[list] = None
    timestamp: Optional[str] = None
    introduced: bool = False


class Rosa:
    """
    Main orchestrator for Rosa.
    
    Receives user input, stores it in session context,
    and coordinates with planner and memory modules.
    """
    
    def __init__(self, memory_file: str = "rosa_memory.json", max_interactions: int = 100):
        """
        Initialize Rosa.
        
        Args:
            memory_file: Path to JSON file for memory persistence
            max_interactions: Maximum number of interactions to store
        """
        self.identity = IDENTITY
        # Planner completely removed - execution mode only
        # No planner attribute exists - structurally impossible to invoke
        self.memory = Memory(memory_file, max_interactions)
        self.session_context: Optional[SessionContext] = None
        
        # Stateful interaction: pending action for multi-turn interactions
        # Structure: {"action": str, "command": str, "candidates": List[str], "original_input": str}
        # None when no pending action
        self.pending_action: Optional[Dict[str, Any]] = None
        
        # Initialize coding skill
        try:
            from .skills.coding import CodingSkill
            self.coding_skill = CodingSkill()
        except ImportError:
            self.coding_skill = None
    
    def introduce(self) -> str:
        """
        Get Rosa's introduction message.
        
        Returns:
            Introduction string
        """
        return self.identity.get_introduction()
    
    def process_input(self, user_input: str) -> Dict[str, Any]:
        """
        Process user input and execute coding commands or handle requests.
        
        EXECUTION MODE ONLY - No planning, no task breakdown.
        
        STATEFUL INTERACTION: If pending_action exists, resolve it FIRST.
        This enables multi-turn interactions (e.g., path selection).
        Pending action has ABSOLUTE PRIORITY - no command detection before this.
        
        INVARIANT: This function ALWAYS returns a Dict[str, Any].
        Never returns None, never returns list, never falls through.
        
        Args:
            user_input: The user's goal or request
            
        Returns:
            Dict with "type" key: "coding" or "error"
        """
        # CRITICAL: Pending action resolution has ABSOLUTE PRIORITY
        # Must check BEFORE any other processing, including session context
        # This ensures raw paths and any input resolve pending actions
        if self.pending_action is not None:
            result = self._resolve_pending_action(user_input)
            # ENFORCE INVARIANT: resolver must return dict
            assert isinstance(result, dict), \
                f"BUG: _resolve_pending_action returned {type(result)}, expected dict"
            assert "type" in result, \
                "BUG: _resolve_pending_action result missing 'type' key"
            
            # Store input in session context (after resolution)
            from datetime import datetime
            if self.session_context is None:
                self.session_context = SessionContext(
                    user_input=user_input,
                    timestamp=datetime.now().isoformat(),
                    introduced=False
                )
            else:
                self.session_context.user_input = user_input
                self.session_context.timestamp = datetime.now().isoformat()
            
            # Store interaction in memory
            self.memory.add_interaction(
                user_input=user_input,
                plan=[],  # No plans in execution mode
                timestamp=self.session_context.timestamp
            )
            return result
        
        # Store input in session context
        from datetime import datetime
        if self.session_context is None:
            self.session_context = SessionContext(
                user_input=user_input,
                timestamp=datetime.now().isoformat(),
                introduced=False
            )
        else:
            self.session_context.user_input = user_input
            self.session_context.timestamp = datetime.now().isoformat()
        
        # Check if this is a coding command - ALWAYS try coding first
        coding_result = self._handle_coding_command(user_input)
        
        # ENFORCE INVARIANT: coding_result is either dict or None
        assert coding_result is None or isinstance(coding_result, dict), \
            f"BUG: _handle_coding_command returned {type(coding_result)}, expected dict or None"
        
        if coding_result is not None:
            # ENFORCE INVARIANT: coding_result must be a dict with "type" key
            assert isinstance(coding_result, dict), \
                f"BUG: coding_result is not a dict: {type(coding_result)}"
            assert "type" in coding_result, \
                "BUG: coding_result dict missing 'type' key"
            
            # Store interaction in memory
            self.memory.add_interaction(
                user_input=user_input,
                plan=[],  # No plans in execution mode
                timestamp=self.session_context.timestamp
            )
            return coding_result
        
        # If not a coding command, return structured error dict
        # This is the ONLY path for non-coding commands
        error_dict: Dict[str, Any] = {
            "type": "error",
            "success": False,
            "error": f"Request not recognized as a coding command. Rosa is in execution mode only.\nExample commands:\n  - Explain the function X in file Y\n  - Suggest improvements for file Z\n  - Generate boilerplate for a class Task\n  - Refactor module utils.py safely"
        }
        return error_dict
    
    def _handle_coding_command(self, user_input: str) -> Optional[Dict[str, Any]]:
        """
        Handle coding-related commands.
        
        INVARIANT: If coding intent detected, MUST return a dict (never None).
        This prevents fallback to planner.
        
        Args:
            user_input: User's input
            
        Returns:
            Dict[str, Any] with "type": "coding" if coding intent detected
            None if NOT a coding command (allows process_input to return error)
        """
        # If coding skill unavailable, return error dict (not None)
        if not self.coding_skill:
            error_dict: Dict[str, Any] = {
                "type": "coding",
                "success": False,
                "error": "Coding skill not available. Please check imports.",
                "command": "unknown"
            }
            return error_dict
        
        input_lower = user_input.lower()
        
        # BROAD coding intent detection - catch all variations
        coding_keywords = [
            "explain", "what does", "describe", "how does",
            "improve", "optimize", "suggest", "better", "enhance",
            "boilerplate", "template", "generate code", "generate",
            "refactor", "restructure", "reorganize"
        ]
        
        has_coding_intent = any(keyword in input_lower for keyword in coding_keywords)
        
        # If coding intent detected, route to appropriate handler
        # ENFORCE INVARIANT: All handlers MUST return dict
        if has_coding_intent:
            result: Optional[Dict[str, Any]] = None
            
            if any(keyword in input_lower for keyword in ["explain", "what does", "describe", "how does"]):
                result = self._handle_explain_command(user_input)
            elif any(keyword in input_lower for keyword in ["improve", "optimize", "suggest", "better", "enhance"]):
                result = self._handle_improve_command(user_input)
            elif any(keyword in input_lower for keyword in ["boilerplate", "template", "generate code", "generate"]):
                result = self._handle_boilerplate_command(user_input)
            elif any(keyword in input_lower for keyword in ["refactor", "restructure", "reorganize"]):
                result = self._handle_refactor_command(user_input)
            else:
                # Coding intent detected but no specific handler - return error
                result = {
                    "type": "coding",
                    "success": False,
                    "error": "Coding intent detected but command unclear. Use: explain, suggest improvements, refactor, or generate boilerplate.",
                    "command": "unknown"
                }
            
            # ENFORCE INVARIANT: result must be a dict with "type" key
            assert result is not None, \
                "BUG: Coding intent detected but handler returned None"
            assert isinstance(result, dict), \
                f"BUG: Handler returned {type(result)}, expected dict"
            assert "type" in result, \
                "BUG: Handler result missing 'type' key"
            assert result["type"] == "coding", \
                f"BUG: Handler result type is '{result.get('type')}', expected 'coding'"
            
            return result
        
        # No coding intent - return None (not a coding command)
        # This is the ONLY path that returns None
        return None
    
    def _handle_explain_command(self, user_input: str) -> Dict[str, Any]:
        """
        Handle explain code commands.
        
        INVARIANT: Always returns Dict[str, Any] with "type": "coding"
        """
        # Extract file path and target from input
        file_path = self._extract_file_path(user_input)
        target = self._extract_target(user_input, ["function", "class"])
        
        # If no file path found, try to infer from context
        if not file_path:
            # Check if user provided a directory - list files
            if self._is_directory_reference(user_input):
                result = self._handle_directory_reference(user_input, "explain", target=target)
            else:
                result = {
                    "type": "coding",
                    "success": False,
                    "error": "No file path found. Example: 'Explain the function calculate in utils.py'"
                }
        else:
            # Try to resolve path - may raise AmbiguousPathError
            try:
                # Always invoke LLM - never exit early
                result = self.coding_skill.explain_code(file_path, function_name=target)
                result["type"] = "coding"
                result["command"] = "explain"
            except Exception as e:
                # Check if this is an ambiguity error that needs stateful resolution
                from .skills.coding.path_resolver import AmbiguousPathError
                if isinstance(e, AmbiguousPathError):
                    # Set pending action for path selection
                    self.pending_action = {
                        "action": "select_path",
                        "command": "explain",
                        "candidates": [str(p) for p in e.matches],
                        "original_input": user_input,
                        "target": target  # Preserve function/class name
                    }
                    result = {
                        "type": "coding",
                        "success": False,
                        "error": str(e) + "\n\nPlease specify the exact path from the list above.",
                        "requires_selection": True
                    }
                else:
                    # Other error - return as-is
                    result = {
                        "type": "coding",
                        "success": False,
                        "error": str(e)
                    }
        
        # ENFORCE INVARIANT
        assert isinstance(result, dict) and result.get("type") == "coding", \
            f"BUG: _handle_explain_command returned invalid result: {type(result)}"
        return result
    
    def _handle_improve_command(self, user_input: str) -> Dict[str, Any]:
        """
        Handle improvement suggestions commands.
        
        INVARIANT: Always returns Dict[str, Any] with "type": "coding"
        """
        from pathlib import Path
        
        file_path = self._extract_file_path(user_input)
        
        # Check if extracted path is actually a directory
        if file_path:
            test_path = Path(file_path)
            # Check if it's a directory (relative to project root or absolute)
            project_root = Path.cwd()
            for path in [project_root] + list(project_root.parents):
                if (path / "README.md").exists():
                    project_root = path
                    break
            
            if (test_path.exists() and test_path.is_dir()) or \
               ((project_root / file_path).exists() and (project_root / file_path).is_dir()):
                # Extracted path is a directory - handle as directory reference
                result = self._handle_directory_reference(user_input, "improve")
            else:
                # Try to use as file path
                try:
                    result = self.coding_skill.suggest_improvements(file_path)
                    result["type"] = "coding"
                    result["command"] = "improve"
                except Exception as e:
                    from .skills.coding.path_resolver import AmbiguousPathError
                    if isinstance(e, AmbiguousPathError):
                        self.pending_action = {
                            "action": "select_path",
                            "command": "improve",
                            "candidates": [str(p) for p in e.matches],
                            "original_input": user_input
                        }
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e) + "\n\nPlease specify the exact path from the list above.",
                            "requires_selection": True
                        }
                    else:
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e)
                        }
        elif self._is_directory_reference(user_input):
            # No file path but directory reference detected
            result = self._handle_directory_reference(user_input, "improve")
        else:
            # Try to extract any word that might be a filename
            file_path = self._infer_filename(user_input)
            if not file_path:
                result = {
                    "type": "coding",
                    "success": False,
                    "error": "No file path found. Example: 'Suggest improvements for utils.py'"
                }
            else:
                try:
                    result = self.coding_skill.suggest_improvements(file_path)
                    result["type"] = "coding"
                    result["command"] = "improve"
                except Exception as e:
                    from .skills.coding.path_resolver import AmbiguousPathError
                    if isinstance(e, AmbiguousPathError):
                        self.pending_action = {
                            "action": "select_path",
                            "command": "improve",
                            "candidates": [str(p) for p in e.matches],
                            "original_input": user_input
                        }
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e) + "\n\nPlease specify the exact path from the list above.",
                            "requires_selection": True
                        }
                    else:
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e)
                        }
        
        # ENFORCE INVARIANT
        assert isinstance(result, dict) and result.get("type") == "coding", \
            f"BUG: _handle_improve_command returned invalid result: {type(result)}"
        return result
    
    def _handle_boilerplate_command(self, user_input: str) -> Dict[str, Any]:
        """
        Handle boilerplate generation commands.
        
        INVARIANT: Always returns Dict[str, Any] with "type": "coding"
        """
        # Determine template type
        input_lower = user_input.lower()
        if "class" in input_lower:
            template_type = "class"
            name = self._extract_name(user_input, "class")
        elif "function" in input_lower or "func" in input_lower:
            template_type = "function"
            name = self._extract_name(user_input, "function")
        elif "module" in input_lower:
            template_type = "module"
            name = self._extract_name(user_input, "module")
        else:
            template_type = "class"  # Default
            name = "MyClass"
        
        result = self.coding_skill.generate_boilerplate(template_type, name=name)
        result["type"] = "coding"
        result["command"] = "boilerplate"
        
        # ENFORCE INVARIANT
        assert isinstance(result, dict) and result.get("type") == "coding", \
            f"BUG: _handle_boilerplate_command returned invalid result: {type(result)}"
        return result
    
    def _handle_refactor_command(self, user_input: str) -> Dict[str, Any]:
        """
        Handle refactoring suggestions commands.
        
        INVARIANT: Always returns Dict[str, Any] with "type": "coding"
        """
        from pathlib import Path
        
        file_path = self._extract_file_path(user_input)
        
        # Check if extracted path is actually a directory
        if file_path:
            test_path = Path(file_path)
            # Check if it's a directory (relative to project root or absolute)
            project_root = Path.cwd()
            for path in [project_root] + list(project_root.parents):
                if (path / "README.md").exists():
                    project_root = path
                    break
            
            if (test_path.exists() and test_path.is_dir()) or \
               ((project_root / file_path).exists() and (project_root / file_path).is_dir()):
                # Extracted path is a directory - handle as directory reference
                result = self._handle_directory_reference(user_input, "refactor")
            else:
                # Try to use as file path
                try:
                    result = self.coding_skill.refactor_suggestions(file_path)
                    result["type"] = "coding"
                    result["command"] = "refactor"
                except Exception as e:
                    from .skills.coding.path_resolver import AmbiguousPathError
                    if isinstance(e, AmbiguousPathError):
                        self.pending_action = {
                            "action": "select_path",
                            "command": "refactor",
                            "candidates": [str(p) for p in e.matches],
                            "original_input": user_input
                        }
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e) + "\n\nPlease specify the exact path from the list above.",
                            "requires_selection": True
                        }
                    else:
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e)
                        }
        elif self._is_directory_reference(user_input):
            # No file path but directory reference detected
            result = self._handle_directory_reference(user_input, "refactor")
        else:
            file_path = self._infer_filename(user_input)
            if not file_path:
                result = {
                    "type": "coding",
                    "success": False,
                    "error": "No file path found. Example: 'Refactor module utils.py safely'"
                }
            else:
                try:
                    result = self.coding_skill.refactor_suggestions(file_path)
                    result["type"] = "coding"
                    result["command"] = "refactor"
                except Exception as e:
                    from .skills.coding.path_resolver import AmbiguousPathError
                    if isinstance(e, AmbiguousPathError):
                        self.pending_action = {
                            "action": "select_path",
                            "command": "refactor",
                            "candidates": [str(p) for p in e.matches],
                            "original_input": user_input
                        }
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e) + "\n\nPlease specify the exact path from the list above.",
                            "requires_selection": True
                        }
                    else:
                        result = {
                            "type": "coding",
                            "success": False,
                            "error": str(e)
                        }
        
        # ENFORCE INVARIANT
        assert isinstance(result, dict) and result.get("type") == "coding", \
            f"BUG: _handle_refactor_command returned invalid result: {type(result)}"
        return result
    
    def _extract_file_path(self, text: str) -> Optional[str]:
        """
        Extract file path from text with intelligent resolution.
        
        Handles:
        - Quoted or unquoted paths
        - Paths with or without extensions
        - Paths in various formats
        """
        import re
        
        # Look for file paths (quoted or unquoted, with or without extension)
        patterns = [
            r'["\']([^"\']+\.(py|js|ts|java|cpp|c|go|rs|rb|php|html|css|json|yaml|yml|md|txt))["\']',
            r'["\']([^"\']+?)["\']',  # Any quoted string (fallback)
            r'(\S+\.(py|js|ts|java|cpp|c|go|rs|rb|php|html|css|json|yaml|yml|md|txt))',  # With extension
            r'(?:file|module|in|for)\s+([a-zA-Z0-9_/\\]+\.py)',  # "file utils.py" or "in utils.py"
            r'(?:file|module|in|for)\s+([a-zA-Z0-9_/\\]+)',  # Without extension
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                path = match.group(1)
                # Basic validation - should look like a file path
                if '/' in path or '\\' in path or '.' in path or path.isalnum():
                    return path
        
        return None
    
    def _extract_target(self, text: str, keywords: list) -> Optional[str]:
        """Extract target (function/class name) from text."""
        import re
        for keyword in keywords:
            pattern = rf'{keyword}\s+(\w+)'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return None
    
    def _extract_name(self, text: str, keyword: str) -> str:
        """Extract name for boilerplate generation."""
        import re
        pattern = rf'{keyword}\s+(?:called|named)?\s*["\']?(\w+)["\']?'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
        return None
    
    def _is_directory_reference(self, text: str) -> bool:
        """Check if text references a directory."""
        import re
        # Check for directory-like patterns
        dir_patterns = [
            r'\bskills\b',
            r'\bhybrid_agent\b',
            r'[a-zA-Z_]+/$',
            r'[a-zA-Z_]+\\'
        ]
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in dir_patterns)
    
    def _handle_directory_reference(self, user_input: str, command: str, target: Optional[str] = None) -> Dict[str, Any]:
        """
        Handle when user provides a directory instead of a file.
        
        DIRECTORY INPUT IS NOT AN ERROR - enumerate files and ask user to select.
        Sets pending_action for stateful path selection.
        
        INVARIANT: Always returns Dict[str, Any] with "type": "coding"
        
        Args:
            user_input: Original user input
            command: Command type (explain, improve, refactor)
            target: Optional function/class name (for explain command)
        """
        from pathlib import Path
        
        # Extract directory name from input
        import re
        dir_match = re.search(r'\b(skills|hybrid_agent[/\\]skills)\b', user_input, re.IGNORECASE)
        if dir_match:
            dir_name = dir_match.group(1)
        else:
            # Try to find any directory reference
            words = user_input.split()
            dir_name = None
            for word in words:
                test_path = Path(word)
                if test_path.exists() and test_path.is_dir():
                    dir_name = word
                    break
        
        # Find project root
        project_root = Path.cwd()
        for path in [project_root] + list(project_root.parents):
            if (path / "README.md").exists():
                project_root = path
                break
        
        # Try to resolve directory
        if dir_name:
            dir_path = project_root / dir_name
            if not dir_path.exists():
                dir_path = Path(dir_name)
        else:
            # Default to skills directory
            dir_path = project_root / "skills"
            if not dir_path.exists():
                dir_path = project_root / "hybrid_agent" / "skills"
        
        if dir_path.exists() and dir_path.is_dir():
            # Enumerate all Python files
            py_files = list(dir_path.rglob("*.py"))
            py_files = [f for f in py_files if "__pycache__" not in str(f) and f.is_file()]
            
            if py_files:
                # Format file list for user selection
                file_list = []
                file_paths = []
                for i, f in enumerate(py_files[:10], 1):  # Limit to 10 files
                    rel_path = f.relative_to(project_root)
                    file_list.append(f"{i}. {rel_path}")
                    file_paths.append(str(rel_path))
                
                files_str = "\n".join(file_list)
                if len(py_files) > 10:
                    files_str += f"\n... and {len(py_files) - 10} more files"
                    # Include all files in candidates, not just first 10
                    file_paths = [str(f.relative_to(project_root)) for f in py_files]
                
                # Set pending action for stateful path selection
                self.pending_action = {
                    "action": "select_path",
                    "command": command,
                    "candidates": file_paths,
                    "original_input": user_input,
                    "target": target  # Preserve for explain command
                }
                
                return {
                    "type": "coding",
                    "success": False,
                    "error": f"Directory provided: {dir_path.relative_to(project_root)}\n\nFound {len(py_files)} Python file(s):\n{files_str}\n\nPlease specify ONE file to {command}.",
                    "is_directory": True,
                    "requires_selection": True,
                    "files": file_paths
                }
        
        return {
            "type": "coding",
            "success": False,
            "error": f"Directory not found or empty. Please specify a file path for {command}."
        }
    
    def _infer_filename(self, text: str) -> Optional[str]:
        """Try to infer a filename from text when no explicit path is found."""
        import re
        # Look for words that might be filenames
        words = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', text)
        # Filter out common command words
        command_words = {'explain', 'suggest', 'improve', 'refactor', 'generate', 'boilerplate', 
                        'for', 'the', 'function', 'class', 'module', 'in', 'file'}
        candidates = [w for w in words if w.lower() not in command_words]
        # Return first candidate (user can be more specific if needed)
        return candidates[0] if candidates else None
    
    def _resolve_pending_action(self, user_input: str) -> Dict[str, Any]:
        """
        Resolve a pending action (e.g., path selection from ambiguous input).
        
        This method handles multi-turn interactions by:
        1. Validating the user's selection
        2. Executing the original command with the selected path
        3. Clearing pending_action on success
        
        INVARIANT: Always returns Dict[str, Any] with "type": "coding" or "error"
        
        Args:
            user_input: User's response (should be a path or selection)
            
        Returns:
            Dict with coding result or error
        """
        if self.pending_action is None:
            # No pending action - should not happen, but handle gracefully
            return {
                "type": "error",
                "success": False,
                "error": "No pending action to resolve."
            }
        
        action = self.pending_action.get("action")
        command = self.pending_action.get("command")
        candidates = self.pending_action.get("candidates", [])
        original_input = self.pending_action.get("original_input", "")
        target = self.pending_action.get("target")  # For explain command
        
        if action != "select_path":
            # Unknown action type - clear and return error
            self.pending_action = None
            return {
                "type": "error",
                "success": False,
                "error": f"Unknown pending action type: {action}"
            }
        
        # Normalize user input (strip quotes, whitespace)
        selected_path = user_input.strip().strip('"\'')
        
        # Try to match user input to candidates
        # Allow numeric selection (1, 2, 3...) or path matching (relative or absolute)
        matched_path = None
        
        # Check for numeric selection
        try:
            index = int(selected_path) - 1  # Convert to 0-based
            if 0 <= index < len(candidates):
                matched_path = candidates[index]
        except ValueError:
            # Not a number - try path matching
            from pathlib import Path
            
            # Check if input is an absolute path
            input_path = Path(selected_path)
            is_absolute = input_path.is_absolute()
            
            # Find project root for relative path resolution
            project_root = Path.cwd()
            for path in [project_root] + list(project_root.parents):
                if (path / "README.md").exists():
                    project_root = path
                    break
            
            if is_absolute and input_path.exists() and input_path.is_file():
                # Absolute path provided - try to match against candidates
                # Convert absolute path to relative path for matching
                try:
                    rel_path = str(input_path.relative_to(project_root))
                except ValueError:
                    # Path is outside project root - use as-is if it's a valid file
                    matched_path = str(input_path)
                else:
                    # Try to match relative path against candidates
                    for candidate in candidates:
                        # Normalize paths for comparison (handle Windows/Unix separators)
                        candidate_normalized = candidate.replace('\\', '/')
                        rel_path_normalized = rel_path.replace('\\', '/')
                        
                        if candidate_normalized == rel_path_normalized or \
                           candidate_normalized.endswith(rel_path_normalized) or \
                           rel_path_normalized.endswith(candidate_normalized):
                            matched_path = candidate
                            break
                    
                    # If no match found but file exists, use the absolute path directly
                    if not matched_path:
                        matched_path = str(input_path)
            else:
                # Relative path or path-like string - try matching against candidates
                # Try exact match first
                for candidate in candidates:
                    candidate_normalized = candidate.replace('\\', '/')
                    selected_normalized = selected_path.replace('\\', '/')
                    
                    if candidate_normalized == selected_normalized or \
                       candidate_normalized.endswith(selected_normalized) or \
                       selected_normalized.endswith(candidate_normalized):
                        matched_path = candidate
                        break
                
                # Try partial match (e.g., "utils.py" matches "skills/utils.py")
                if not matched_path:
                    for candidate in candidates:
                        candidate_normalized = candidate.replace('\\', '/')
                        selected_normalized = selected_path.replace('\\', '/')
                        
                        if selected_normalized in candidate_normalized or \
                           candidate_normalized.endswith(selected_normalized):
                            matched_path = candidate
                            break
                
                # If still no match, try resolving as a file path relative to project root
                if not matched_path:
                    test_path = project_root / selected_path
                    if test_path.exists() and test_path.is_file():
                        try:
                            matched_path = str(test_path.relative_to(project_root))
                        except ValueError:
                            matched_path = str(test_path)
        
        if not matched_path:
            # Invalid selection - return error but keep pending_action
            return {
                "type": "coding",
                "success": False,
                "error": f"Invalid selection: '{selected_path}'\n\nPlease choose one of:\n" + 
                         "\n".join([f"{i+1}. {c}" for i, c in enumerate(candidates[:20])]) +
                         (f"\n... and {len(candidates) - 20} more" if len(candidates) > 20 else "")
            }
        
        # Clear pending action before executing (prevents infinite loops)
        self.pending_action = None
        
        # Execute the original command with selected path
        try:
            if command == "explain":
                result = self.coding_skill.explain_code(matched_path, function_name=target)
                result["type"] = "coding"
                result["command"] = "explain"
            elif command == "improve":
                result = self.coding_skill.suggest_improvements(matched_path)
                result["type"] = "coding"
                result["command"] = "improve"
            elif command == "refactor":
                result = self.coding_skill.refactor_suggestions(matched_path)
                result["type"] = "coding"
                result["command"] = "refactor"
            else:
                # Unknown command - should not happen
                return {
                    "type": "error",
                    "success": False,
                    "error": f"Unknown command type in pending action: {command}"
                }
            
            # ENFORCE INVARIANT
            assert isinstance(result, dict) and result.get("type") == "coding", \
                f"BUG: Command handler returned invalid result: {type(result)}"
            
            return result
            
        except Exception as e:
            # Error executing command - return error dict
            return {
                "type": "coding",
                "success": False,
                "error": f"Error executing {command} on '{matched_path}': {str(e)}"
            }
    
    def get_context(self) -> Optional[SessionContext]:
        """Get the current session context."""
        return self.session_context

