"""
Safe file reader with intelligent path resolution and search.
"""

import os
from pathlib import Path
from typing import Optional, List, Tuple


def find_project_root() -> Path:
    """
    Find the project root directory (containing README.md).
    
    Returns:
        Path to project root
    """
    current = Path.cwd()
    
    # Look for README.md in current and parent directories
    for path in [current] + list(current.parents):
        if (path / "README.md").exists():
            return path
    
    # Fallback to current directory
    return current


def search_file(filename: str, base_path: Optional[Path] = None) -> List[Tuple[Path, str]]:
    """
    Search for a file in the project tree.
    
    Args:
        filename: Filename to search for (may or may not have extension)
        base_path: Base directory to search from (defaults to project root)
        
    Returns:
        List of tuples (path, relative_path_string) for found files
    """
    if base_path is None:
        base_path = find_project_root()
    
    results = []
    
    # Normalize filename
    if not filename.endswith('.py'):
        filename_py = filename + '.py'
    else:
        filename_py = filename
        filename = filename[:-3]  # Remove .py for search
    
    # Directories to ignore
    ignore_dirs = {'__pycache__', '.git', 'venv', 'env', '.venv', 'node_modules', '.pytest_cache'}
    
    # Search patterns
    patterns = [
        filename_py,  # Exact match with .py
        filename,     # Without extension
    ]
    
    # Walk the directory tree
    for root, dirs, files in os.walk(base_path):
        # Filter out ignored directories
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        
        root_path = Path(root)
        
        # Check for exact matches
        for pattern in patterns:
            if pattern in files:
                full_path = root_path / pattern
                try:
                    rel_path = full_path.relative_to(base_path)
                    results.append((full_path, str(rel_path)))
                except ValueError:
                    # Path not relative to base, use absolute
                    results.append((full_path, str(full_path)))
    
    # Remove duplicates while preserving order
    seen = set()
    unique_results = []
    for path, rel_str in results:
        if str(path) not in seen:
            seen.add(str(path))
            unique_results.append((path, rel_str))
    
    return unique_results


def read_file(file_path: str, base_path: Optional[str] = None) -> str:
    """
    Read the content of a Python file safely with intelligent path resolution.
    
    If file is not found, searches the project tree automatically.
    
    Args:
        file_path: Path to the file (relative or absolute, may be missing .py)
        base_path: Optional base directory for relative paths
        
    Returns:
        File content as string
        
    Raises:
        FileNotFoundError: If the file does not exist and cannot be found via search
        PermissionError: If permission is denied
        UnicodeDecodeError: If file encoding is invalid
    """
    project_root = find_project_root()
    
    # Resolve base path
    if base_path:
        base = Path(base_path)
    else:
        base = project_root
    
    # Try direct path first
    if os.path.isabs(file_path):
        full_path = Path(file_path)
    else:
        # Try relative to base_path
        full_path = base / file_path
        if not full_path.exists():
            # Try relative to project root
            full_path = project_root / file_path
        if not full_path.exists():
            # Try relative to skills/ directory
            skills_path = project_root / "skills" / file_path
            if skills_path.exists():
                full_path = skills_path
    
    # If still not found, search the project tree
    if not full_path.exists() or not full_path.is_file():
        search_results = search_file(file_path, project_root)
        
        if len(search_results) == 1:
            # Exactly one match - use it automatically
            full_path, _ = search_results[0]
        elif len(search_results) > 1:
            # Multiple matches - prefer skills/ directory
            skills_matches = [(p, r) for p, r in search_results if 'skills' in str(p).lower() and '__pycache__' not in str(p)]
            if skills_matches:
                # Use first match in skills/ directory
                full_path, _ = skills_matches[0]
            else:
                # No skills/ match, list all and ask user
                paths_list = "\n".join([f"  - {rel}" for _, rel in search_results])
                raise FileNotFoundError(
                    f"Multiple files found matching '{file_path}':\n{paths_list}\n"
                    f"Please specify the exact path."
                )
        else:
            # No matches found
            raise FileNotFoundError(
                f"File not found: {file_path}\n"
                f"Searched in project root and subdirectories.\n"
                f"Attempted paths:\n"
                f"  - {base / file_path}\n"
                f"  - {project_root / file_path}\n"
                f"  - {project_root / 'skills' / file_path}"
            )
    
    # Check if it's a file (not directory)
    if not full_path.is_file():
        raise FileNotFoundError(f"Path is not a file: {file_path}")
    
    # Check file size (10MB limit)
    MAX_FILE_SIZE = 10 * 1024 * 1024
    file_size = full_path.stat().st_size
    if file_size > MAX_FILE_SIZE:
        raise ValueError(f"File too large ({file_size} bytes). Maximum size: {MAX_FILE_SIZE} bytes")
    
    # Read file content with UTF-8 encoding
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except UnicodeDecodeError:
        raise UnicodeDecodeError(
            'utf-8',
            b'',
            0,
            1,
            f"File encoding error: {file_path}. File may be binary or not UTF-8 encoded."
        )
