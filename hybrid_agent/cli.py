"""
CLI interface for Rosa.
"""

import sys
from typing import Optional, Dict, Any
from .agent import Rosa
from .config import IDENTITY


class CLI:
    """
    Command-line interface for interacting with Rosa.
    
    Allows users to type goals and receive plans.
    """
    
    def __init__(self, memory_file: str = "rosa_memory.json", max_interactions: int = 100):
        """
        Initialize the CLI.
        
        Args:
            memory_file: Path to JSON file for memory persistence
            max_interactions: Maximum number of interactions to store
        """
        self.agent = Rosa(memory_file, max_interactions)
        self.introduced = False
    
    def print_plan(self, plan: list) -> None:
        """
        DEPRECATED: Planning mode is disabled.
        
        This method is kept for backward compatibility but will raise an error
        if called, preventing accidental planner invocation.
        
        Args:
            plan: List of plan step dictionaries (ignored)
            
        Raises:
            RuntimeError: Always - planning mode is disabled
        """
        raise RuntimeError(
            "BUG DETECTED: print_plan() was called. "
            "Planning mode is disabled. "
            "This indicates a code path is incorrectly returning a list. "
            "All coding commands must return dicts with 'type' key."
        )
    
    def run(self) -> None:
        """Run the CLI in interactive mode."""
        print("="*60)
        print(f"{IDENTITY.name} - {IDENTITY.description}")
        print("="*60)
        print("Type your goal in natural language and press Enter.")
        print("Commands: 'exit'/'quit'/'q' to exit, 'history' for history, 'clear' to clear memory.")
        print("="*60 + "\n")
        
        # Introduce Rosa once per session
        if not self.introduced:
            print(f"{IDENTITY.name}: {self.agent.introduce()}\n")
            self.introduced = True
        
        while True:
            try:
                user_input = input(f"{IDENTITY.name} > ").strip()
                
                if not user_input:
                    continue
                
                # Handle special commands
                if user_input.lower() in ['exit', 'quit', 'q']:
                    print(f"\n{IDENTITY.name}: Goodbye!\n")
                    break
                
                if user_input.lower() == 'history':
                    self._show_history()
                    continue
                
                if user_input.lower() == 'clear':
                    self._clear_memory()
                    continue
                
                # Process the goal - execute immediately (no planning mode)
                result = self.agent.process_input(user_input)
                
                # Handle results - execution mode only
                # CRITICAL: Never call print_plan() - planning mode is disabled
                if isinstance(result, dict):
                    if result.get("type") == "coding":
                        self._handle_coding_result(result)
                    elif result.get("type") == "error":
                        print(f"\n{IDENTITY.name}: {result.get('error', 'Unknown error')}\n")
                    else:
                        # Unknown result type - display as error
                        print(f"\n{IDENTITY.name}: Unexpected response format.\n")
                elif isinstance(result, list):
                    # If a list is returned (should never happen), treat as error
                    print(f"\n{IDENTITY.name}: Execution mode active. Planning disabled. Please use coding commands.\n")
                else:
                    # Any other type - treat as error
                    print(f"\n{IDENTITY.name}: Execution mode active. Please use coding commands.\n")
                
            except KeyboardInterrupt:
                print(f"\n\n{IDENTITY.name}: Goodbye!\n")
                break
            except EOFError:
                print(f"\n\n{IDENTITY.name}: Goodbye!\n")
                break
            except Exception as e:
                print(f"\n{IDENTITY.name}: I encountered an error: {e}\n")
    
    def _show_history(self) -> None:
        """Display recent interaction history."""
        interactions = self.agent.memory.get_recent_interactions(5)
        
        if not interactions:
            print(f"\n{IDENTITY.name}: No interaction history found.\n")
            return
        
        print(f"\n{IDENTITY.name}: Recent interactions:\n")
        print("="*60)
        print("HISTORY")
        print("="*60)
        
        for i, interaction in enumerate(interactions, 1):
            print(f"\n[{i}] {interaction.timestamp}")
            print(f"    Input: {interaction.user_input}")
            print(f"    Plan steps: {len(interaction.plan)}")
        
        print("\n" + "="*60 + "\n")
    
    def _clear_memory(self) -> None:
        """Clear agent memory."""
        confirm = input(f"{IDENTITY.name}: Are you sure you want to clear all memory? (yes/no): ").strip().lower()
        if confirm == 'yes':
            self.agent.memory.clear_memory()
            print(f"{IDENTITY.name}: Memory cleared.\n")
        else:
            print(f"{IDENTITY.name}: Memory not cleared.\n")
    
    def _handle_coding_result(self, result: Dict[str, Any]) -> None:
        """
        Handle and display coding skill results.
        
        Args:
            result: Coding result dictionary
        """
        if not result.get("success"):
            error = result.get("error", "Unknown error")
            print(f"\n{IDENTITY.name}: {error}\n")
            return
        
        command = result.get("command", "unknown")
        
        if command == "explain":
            self._display_explanation(result)
        elif command == "improve":
            self._display_improvements(result)
        elif command == "boilerplate":
            self._display_boilerplate(result)
        elif command == "refactor":
            self._display_refactor(result)
        else:
            print(f"\n{IDENTITY.name}: Coding command completed.\n")
    
    def _display_explanation(self, result: Dict[str, Any]) -> None:
        """Display code explanation."""
        print(f"\n{IDENTITY.name}: Code Explanation\n")
        print("=" * 60)
        print(f"File: {result.get('file_path', 'Unknown')}")
        if result.get('target'):
            print(f"Target: {result.get('target')}")
        print("=" * 60)
        print(f"\n{result.get('explanation', 'No explanation available')}\n")
        print("=" * 60 + "\n")
    
    def _display_improvements(self, result: Dict[str, Any]) -> None:
        """Display improvement suggestions."""
        print(f"\n{IDENTITY.name}: Improvement Suggestions\n")
        print("=" * 60)
        print(f"File: {result.get('file_path', 'Unknown')}")
        print(f"Suggestions found: {result.get('count', 0)}")
        print("=" * 60)
        print(f"\n{result.get('suggestions', 'No suggestions available')}\n")
        print("=" * 60 + "\n")
    
    def _display_boilerplate(self, result: Dict[str, Any]) -> None:
        """Display generated boilerplate."""
        print(f"\n{IDENTITY.name}: Generated Boilerplate\n")
        print("=" * 60)
        print(f"Type: {result.get('template_type', 'Unknown')}")
        print("=" * 60)
        print("\n```python")
        print(result.get('code', 'No code generated'))
        print("```\n")
        print("=" * 60 + "\n")
    
    def _display_refactor(self, result: Dict[str, Any]) -> None:
        """Display refactoring suggestions."""
        print(f"\n{IDENTITY.name}: Refactoring Suggestions\n")
        print("=" * 60)
        print(f"File: {result.get('file_path', 'Unknown')}")
        print(f"Suggestions found: {result.get('count', 0)}")
        print("=" * 60)
        print(f"\n{result.get('suggestions', 'No suggestions available')}\n")
        print("=" * 60 + "\n")


def main():
    """Entry point for CLI."""
    cli = CLI()
    cli.run()


if __name__ == "__main__":
    main()

