"""
Abstract base class for LLM providers.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any


class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    
    Allows easy swapping of LLM implementations.
    """
    
    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            system_prompt: System prompt defining the agent's behavior
            user_prompt: User's input/goal
            
        Returns:
            LLM response as a string
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if the LLM provider is available and configured.
        
        Returns:
            True if available, False otherwise
        """
        pass

