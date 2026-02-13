"""
Skills directory consolidation helper.

Detects and provides guidance for consolidating duplicate skills directories.
"""

from pathlib import Path
from typing import List, Tuple, Optional


def find_project_root() -> Path:
    """Find project root by locating README.md."""
    current = Path.cwd()
    for path in [current] + list(current.parents):
        if (path / "README.md").exists():
            return path
    return current


def detect_skills_directories() -> List[Tuple[Path, str]]:
    """
    Detect all skills directories in the project.
    
    Returns:
        List of tuples (path, description) for each skills directory found
    """
    project_root = find_project_root()
    skills_dirs = []
    
    # Check for top-level skills/
    top_level = project_root / "skills"
    if top_level.exists() and top_level.is_dir():
        skills_dirs.append((top_level, "Canonical top-level skills directory"))
    
    # Check for hybrid_agent/skills/
    hybrid_agent_skills = project_root / "hybrid_agent" / "skills"
    if hybrid_agent_skills.exists() and hybrid_agent_skills.is_dir():
        skills_dirs.append((hybrid_agent_skills, "Secondary skills directory in hybrid_agent"))
    
    # Search for other skills directories
    for path in project_root.rglob("skills"):
        if path.is_dir() and "__pycache__" not in str(path):
            if path not in [p for p, _ in skills_dirs]:
                skills_dirs.append((path, "Additional skills directory"))
    
    return skills_dirs


def get_canonical_skills_path() -> Optional[Path]:
    """
    Get the canonical (preferred) skills directory path.
    
    Returns:
        Path to canonical skills directory, or None if not found
    """
    project_root = find_project_root()
    top_level = project_root / "skills"
    
    if top_level.exists() and top_level.is_dir():
        return top_level
    
    return None


def check_consolidation_status() -> dict:
    """
    Check the status of skills directory consolidation.
    
    Returns:
        Dictionary with consolidation status and recommendations
    """
    skills_dirs = detect_skills_directories()
    canonical = get_canonical_skills_path()
    
    if len(skills_dirs) == 0:
        return {
            "status": "no_skills_dirs",
            "message": "No skills directories found.",
            "canonical": None,
            "others": []
        }
    elif len(skills_dirs) == 1:
        return {
            "status": "consolidated",
            "message": "Skills directory is consolidated.",
            "canonical": str(skills_dirs[0][0]),
            "others": []
        }
    else:
        # Multiple directories found
        canonical_path = canonical if canonical else None
        others = [(str(p), desc) for p, desc in skills_dirs if p != canonical_path]
        
        if canonical_path:
            return {
                "status": "has_duplicates",
                "message": f"Canonical skills directory: {canonical_path}\nFound {len(others)} additional skills directory(ies).",
                "canonical": str(canonical_path),
                "others": others,
                "recommendation": "Rosa prefers the top-level /skills directory. Consider manually consolidating duplicate directories."
            }
        else:
            return {
                "status": "no_canonical",
                "message": f"Found {len(skills_dirs)} skills directories, but no canonical top-level /skills directory.",
                "canonical": None,
                "others": [(str(p), desc) for p, desc in skills_dirs],
                "recommendation": "Create a top-level /skills directory and consolidate all skills modules there."
            }

