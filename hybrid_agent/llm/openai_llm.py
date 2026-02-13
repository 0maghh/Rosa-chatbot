"""
OpenAI LLM implementation for Rosa.
"""

import os
import json
from typing import Optional
from .base import LLMProvider


class OpenAILLM(LLMProvider):
    """
    OpenAI-based LLM implementation.
    
    Reads API key from OPENAI_API_KEY environment variable.
    """
    
    def __init__(self, model: str = "gpt-4o-mini", api_key: Optional[str] = None):
        """
        Initialize OpenAI LLM provider.
        
        Args:
            model: OpenAI model to use (default: gpt-4o-mini)
            api_key: OpenAI API key (if None, reads from OPENAI_API_KEY env var)
        """
        self.model = model
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._client = None
        self._check_imports()
    
    def _check_imports(self) -> None:
        """Check if required OpenAI package is available."""
        try:
            from openai import OpenAI
            self._openai_client_class = OpenAI
        except ImportError:
            self._openai_client_class = None
    
    def is_available(self) -> bool:
        """
        Check if OpenAI LLM is available and configured.
        
        Returns:
            True if available, False otherwise
        """
        if self._openai_client_class is None:
            return False
        if not self.api_key:
            return False
        return True
    
    def _get_client(self):
        """Get or create OpenAI client."""
        if self._client is None:
            if not self.is_available():
                raise RuntimeError("OpenAI client not available. Check API key and openai package.")
            self._client = self._openai_client_class(api_key=self.api_key)
        return self._client
    
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """
        Generate a response from OpenAI.
        
        Args:
            system_prompt: System prompt defining the agent's behavior
            user_prompt: User's input/goal
            
        Returns:
            LLM response as a string
        """
        if not self.is_available():
            raise RuntimeError("OpenAI LLM not available. Check configuration.")
        
        client = self._get_client()
        
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {e}")

