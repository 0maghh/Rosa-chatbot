"""
Path resolution module for Rosa's coding subsystem.

Provides deterministic file path resolution with intelligent search.
"""

import os
from pathlib import Path
from typing import List, Optional


class AmbiguousPathError(Exception):
    """Raised when multiple files match a given path."""
    
    def __init__(self, user_input: str, matches: List[Path]):
        self.user_input = user_input
        self.matches = matches
        paths_list = "\n".join([f"  - {p}" for p in matches])
        super().__init__(
            f"Multiple files found matching '{user_input}':\n{paths_list}\n"
            f"Please specify the exact path."
        )


def find_project_root() -> Path:
    """
    Locate the project root by walking upward until README.md is found.
    
    Returns:
        Path to project root directory
    """
    current = Path.cwd()
    
    # Walk upward from current directory
    for path in [current] + list(current.parents):
        if (path / "README.md").exists():
            return path
    
    # Fallback to current directory if README.md not found
    return current


def resolve_path(user_input: str, base_path: Optional[Path] = None) -> Path:
    """
    Resolve user-provided path to an actual file path.
    
    Handles:
    - Relative paths (to project root or skills/)
    - Missing .py extension
    - Partial filenames
    - Searches recursively if not found directly
    
    Args:
        user_input: User-provided path (may be partial or missing extension)
        base_path: Optional base directory (defaults to project root)
        
    Returns:
        Resolved Path object
        
    Raises:
        FileNotFoundError: If no matching file is found
        AmbiguousPathError: If multiple files match
    """
    project_root = find_project_root()
    
    if base_path is None:
        base_path = project_root
    
    # Normalize user input
    user_input = user_input.strip().strip('"\'')
    
    # Directories to ignore during search
    ignore_dirs = {
        '__pycache__', '.git', 'venv', 'env', '.venv', 
        'node_modules', '.pytest_cache', '.mypy_cache',
        '__pycache__', '.idea', '.vscode'
    }
    
    # Try direct resolution first
    if os.path.isabs(user_input):
        candidate = Path(user_input)
        if candidate.exists() and candidate.is_file():
            return candidate
    
    # Try relative to base_path
    candidate = base_path / user_input
    if candidate.exists() and candidate.is_file():
        return candidate
    
    # Try relative to project root
    candidate = project_root / user_input
    if candidate.exists() and candidate.is_file():
        return candidate
    
    # Try relative to skills/ directory (canonical top-level)
    skills_dir = project_root / "skills"
    if skills_dir.exists():
        candidate = skills_dir / user_input
        if candidate.exists() and candidate.is_file():
            return candidate
    
    # Try with .py extension
    if not user_input.endswith('.py'):
        for base in [base_path, project_root, skills_dir]:
            if base.exists():
                candidate = base / f"{user_input}.py"
                if candidate.exists() and candidate.is_file():
                    return candidate
    
    # Search recursively in project tree
    matches = _search_recursive(user_input, project_root, ignore_dirs)
    
    if len(matches) == 0:
        # No matches found - list attempted paths
        attempted = [
            base_path / user_input,
            project_root / user_input,
            skills_dir / user_input if skills_dir.exists() else None
        ]
        attempted = [str(p) for p in attempted if p is not None]
        attempted_str = "\n".join([f"  - {p}" for p in attempted])
        raise FileNotFoundError(
            f"File not found: {user_input}\n"
            f"Attempted paths:\n{attempted_str}\n"
            f"Searched recursively in project tree."
        )
    elif len(matches) == 1:
        # Exactly one match - return it
        return matches[0]
    else:
        # Multiple matches - prefer skills/ directory
        skills_matches = [p for p in matches if 'skills' in str(p) and '__pycache__' not in str(p)]
        if skills_matches:
            # Prefer top-level skills/ over hybrid_agent/skills/
            top_level_skills = [p for p in skills_matches if not str(p).startswith('hybrid_agent')]
            if top_level_skills:
                return top_level_skills[0]
            return skills_matches[0]
        
        # Multiple matches, none in skills/ - prefer top-level skills/ if exists
        top_level_skills = project_root / "skills"
        if top_level_skills.exists():
            top_level_matches = [p for p in matches if str(top_level_skills) in str(p)]
            if top_level_matches:
                return top_level_matches[0]
        
        # Multiple matches, none in top-level skills/ - raise ambiguity error
        raise AmbiguousPathError(user_input, matches)


def _search_recursive(filename: str, root: Path, ignore_dirs: set) -> List[Path]:
    """
    Recursively search for a file in the project tree.
    
    Args:
        filename: Filename to search for
        root: Root directory to search from
        ignore_dirs: Set of directory names to ignore
        
    Returns:
        List of matching Path objects
    """
    results = []
    
    # Normalize filename
    if not filename.endswith('.py'):
        patterns = [filename + '.py', filename]
    else:
        patterns = [filename, filename[:-3]]  # With and without .py
    
    # Walk directory tree
    for root_dir, dirs, files in os.walk(root):
        # Filter ignored directories
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        
        root_path = Path(root_dir)
        
        # Skip if in ignored directory
        if any(ignore in str(root_path) for ignore in ignore_dirs):
            continue
        
        # Check for matches
        for pattern in patterns:
            if pattern in files:
                full_path = root_path / pattern
                if full_path.is_file():
                    results.append(full_path)
    
    # Remove duplicates while preserving order
    seen = set()
    unique_results = []
    for path in results:
        path_str = str(path)
        if path_str not in seen:
            seen.add(path_str)
            unique_results.append(path)
    
    return unique_results

