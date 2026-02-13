"""
Token management utilities for Rosa chat engine.

Provides token counting and message trimming to manage context window.
"""

from typing import List, Dict, Any, Tuple


def count_tokens(messages: List[Dict[str, str]]) -> int:
    """
    Estimate token count for a list of messages.
    
    Uses simple approximation: ~4 characters per token.
    For production, use tiktoken library.
    
    Args:
        messages: List of message dicts with 'role' and 'content'
        
    Returns:
        Estimated token count
    """
    try:
        import tiktoken
        encoder = tiktoken.encoding_for_model("gpt-4o-mini")
        
        total = 0
        for msg in messages:
            content = msg.get("content", "")
            total += len(encoder.encode(content))
        return total
    except ImportError:
        # Fallback: rough approximation
        total = 0
        for msg in messages:
            content = msg.get("content", "")
            total += len(content) // 4
        return total


def trim_messages(
    messages: List[Dict[str, str]], 
    max_tokens: int = 12000,
    preserve_system: bool = True,
    preserve_pending: bool = True
) -> List[Dict[str, str]]:
    """
    Trim oldest messages to stay within token budget.
    
    Preserves:
    - System message (first message with role="system")
    - Context about pending actions
    
    Args:
        messages: List of message dicts
        max_tokens: Maximum tokens allowed
        preserve_system: Keep system message
        preserve_pending: Keep recent context
        
    Returns:
        Trimmed message list
    """
    if count_tokens(messages) <= max_tokens:
        return messages
    
    # Preserve system message
    trimmed = []
    system_msg = None
    remaining_msgs = []
    
    for msg in messages:
        if preserve_system and msg.get("role") == "system":
            system_msg = msg
        else:
            remaining_msgs.append(msg)
    
    if system_msg:
        trimmed.append(system_msg)
    
    # Keep most recent messages that fit
    for msg in reversed(remaining_msgs):
        trimmed.insert(len(trimmed) if system_msg else 0, msg)
        if count_tokens(trimmed) > max_tokens:
            trimmed.pop(len(trimmed) - 1)
            break
    
    return trimmed


def get_system_prompt() -> str:
    """Get the system prompt for Rosa chat."""
    return """You are Rosa, an intelligent, helpful assistant.
You can discuss any topic naturally and provide thoughtful, accurate responses.
You also assist with programming and coding questions when asked.
When helping with code, be clear, practical, and reference specific examples.
Respond conversationally and help users with whatever they need."""
