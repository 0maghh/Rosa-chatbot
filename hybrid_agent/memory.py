"""
Memory module with in-memory storage and JSON persistence.
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime


@dataclass
class Interaction:
    """Represents a single interaction with the agent."""
    user_input: str
    plan: List[Dict[str, Any]]
    timestamp: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert Interaction to dictionary."""
        return asdict(self)


class Memory:
    """
    Manages agent memory with in-memory storage and JSON persistence.
    
    Stores last N interactions and persists them to a JSON file.
    """
    
    def __init__(self, memory_file: str = "agent_memory.json", max_interactions: int = 100):
        """
        Initialize the memory module.
        
        Args:
            memory_file: Path to JSON file for persistence
            max_interactions: Maximum number of interactions to keep
        """
        self.memory_file = memory_file
        self.max_interactions = max_interactions
        self.interactions: List[Interaction] = []
        self._load_memory()
    
    def _load_memory(self) -> None:
        """Load interactions from JSON file if it exists."""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.interactions = [
                        Interaction(**item) for item in data.get('interactions', [])
                    ]
                    # Keep only the last max_interactions
                    if len(self.interactions) > self.max_interactions:
                        self.interactions = self.interactions[-self.max_interactions:]
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load memory from {self.memory_file}: {e}")
                self.interactions = []
        else:
            self.interactions = []
    
    def _save_memory(self) -> None:
        """Save interactions to JSON file."""
        try:
            data = {
                'interactions': [interaction.to_dict() for interaction in self.interactions],
                'last_updated': datetime.now().isoformat()
            }
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Could not save memory to {self.memory_file}: {e}")
    
    def add_interaction(self, user_input: str, plan: List[Dict[str, Any]], timestamp: str) -> None:
        """
        Add a new interaction to memory.
        
        Args:
            user_input: The user's input
            plan: The generated plan
            timestamp: ISO format timestamp
        """
        interaction = Interaction(
            user_input=user_input,
            plan=plan,
            timestamp=timestamp
        )
        self.interactions.append(interaction)
        
        # Keep only the last max_interactions
        if len(self.interactions) > self.max_interactions:
            self.interactions = self.interactions[-self.max_interactions:]
        
        # Persist to disk
        self._save_memory()
    
    def get_recent_interactions(self, n: int = 10) -> List[Interaction]:
        """
        Get the most recent N interactions.
        
        Args:
            n: Number of interactions to retrieve
            
        Returns:
            List of Interaction objects
        """
        return self.interactions[-n:] if n > 0 else []
    
    def get_all_interactions(self) -> List[Interaction]:
        """Get all stored interactions."""
        return self.interactions.copy()
    
    def clear_memory(self) -> None:
        """Clear all interactions from memory and disk."""
        self.interactions = []
        if os.path.exists(self.memory_file):
            try:
                os.remove(self.memory_file)
            except IOError as e:
                print(f"Warning: Could not delete memory file {self.memory_file}: {e}")

