"""
Planner module that converts goals into ordered steps.
"""

import json
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from .llm import LLMProvider
from .llm.prompts import SYSTEM_PROMPT, get_planner_prompt


@dataclass
class PlanStep:
    """Represents a single step in a plan."""
    step_id: int
    description: str
    action: str
    priority: str  # "high", "medium", "low"
    estimated_effort: str  # e.g., "5 minutes", "1 hour", "30 minutes"
    dependencies: Optional[List[int]] = None
    
    def __post_init__(self):
        """Initialize dependencies if not provided."""
        if self.dependencies is None:
            self.dependencies = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert PlanStep to dictionary."""
        return {
            "step_id": self.step_id,
            "description": self.description,
            "action": self.action,
            "priority": self.priority,
            "estimated_effort": self.estimated_effort,
            "dependencies": self.dependencies
        }


class Planner:
    """
    Converts a goal into an ordered list of steps.
    
    Uses LLM for reasoning with fallback to mock planner.
    """
    
    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize the planner.
        
        Args:
            llm_provider: Optional LLM provider. If None, attempts to auto-detect.
        """
        self.llm_provider = llm_provider or self._get_default_llm()
    
    def _get_default_llm(self) -> Optional[LLMProvider]:
        """
        Get default LLM provider if available.
        
        Returns:
            LLM provider instance or None
        """
        try:
            from .llm import OpenAILLM
            llm = OpenAILLM()
            if llm.is_available():
                return llm
        except Exception:
            pass
        return None
    
    def _parse_llm_response(self, response: str) -> Optional[List[Dict[str, Any]]]:
        """
        Parse LLM response into plan steps.
        
        Args:
            response: LLM response string
            
        Returns:
            List of plan step dictionaries or None if invalid
        """
        # Try to extract JSON from response (handle markdown code blocks)
        response = response.strip()
        
        # Remove markdown code blocks if present
        if response.startswith("```"):
            lines = response.split("\n")
            # Find the JSON part
            json_start = None
            json_end = None
            for i, line in enumerate(lines):
                if line.strip().startswith("```json") or (line.strip() == "```" and json_start is None):
                    json_start = i + 1
                elif line.strip() == "```" and json_start is not None:
                    json_end = i
                    break
            
            if json_start is not None and json_end is not None:
                response = "\n".join(lines[json_start:json_end])
            elif json_start is not None:
                response = "\n".join(lines[json_start:])
            else:
                # Try to find JSON array
                start_idx = response.find("[")
                end_idx = response.rfind("]")
                if start_idx != -1 and end_idx != -1:
                    response = response[start_idx:end_idx + 1]
        
        # Try to parse JSON
        try:
            plan = json.loads(response)
            if not isinstance(plan, list):
                return None
            
            # Validate and normalize plan steps
            validated_plan = []
            for step in plan:
                if not isinstance(step, dict):
                    continue
                
                # Ensure all required fields exist
                validated_step = {
                    "step_id": step.get("step_id", 0),
                    "description": str(step.get("description", "")),
                    "action": str(step.get("action", "")),
                    "priority": str(step.get("priority", "medium")).lower(),
                    "estimated_effort": str(step.get("estimated_effort", "Unknown")),
                    "dependencies": step.get("dependencies", [])
                }
                
                # Validate priority
                if validated_step["priority"] not in ["high", "medium", "low"]:
                    validated_step["priority"] = "medium"
                
                # Ensure dependencies is a list of integers
                if not isinstance(validated_step["dependencies"], list):
                    validated_step["dependencies"] = []
                validated_step["dependencies"] = [
                    int(d) for d in validated_step["dependencies"] 
                    if isinstance(d, (int, str)) and str(d).isdigit()
                ]
                
                validated_plan.append(validated_step)
            
            if len(validated_plan) == 0:
                return None
            
            return validated_plan
            
        except json.JSONDecodeError:
            return None
    
    def _create_plan_with_llm(self, goal: str, retry: bool = True) -> Optional[List[Dict[str, Any]]]:
        """
        Create a plan using LLM.
        
        Args:
            goal: The user's goal
            retry: Whether to retry once if parsing fails
            
        Returns:
            List of plan step dictionaries or None if failed
        """
        if not self.llm_provider or not self.llm_provider.is_available():
            return None
        
        try:
            user_prompt = get_planner_prompt(goal)
            response = self.llm_provider.generate(SYSTEM_PROMPT, user_prompt)
            plan = self._parse_llm_response(response)
            
            # Retry once if parsing failed
            if plan is None and retry:
                response = self.llm_provider.generate(SYSTEM_PROMPT, user_prompt)
                plan = self._parse_llm_response(response)
            
            return plan
            
        except Exception:
            return None
    
    def create_plan(self, goal: str) -> List[Dict[str, Any]]:
        """
        Convert a goal into an ordered list of steps.
        
        Tries LLM first, falls back to mock planner if LLM is unavailable or fails.
        
        Args:
            goal: The user's goal or request
            
        Returns:
            List of step dictionaries with structure:
            [
                {
                    "step_id": int,
                    "description": str,
                    "action": str,
                    "priority": str,
                    "estimated_effort": str,
                    "dependencies": [int, ...]
                },
                ...
            ]
        """
        # Try LLM first
        plan = self._create_plan_with_llm(goal)
        if plan is not None:
            return plan
        
        # Fallback to mock reasoning
        goal_lower = goal.lower()
        
        # Simple pattern matching for common goals
        if any(keyword in goal_lower for keyword in ["code", "program", "write", "create"]):
            return self._create_coding_plan(goal)
        elif any(keyword in goal_lower for keyword in ["analyze", "review", "examine"]):
            return self._create_analysis_plan(goal)
        elif any(keyword in goal_lower for keyword in ["search", "find", "look"]):
            return self._create_search_plan(goal)
        else:
            return self._create_generic_plan(goal)
    
    def _create_coding_plan(self, goal: str) -> List[Dict[str, Any]]:
        """Create a plan for coding-related goals."""
        steps = [
            PlanStep(
                step_id=1,
                description="Analyze requirements and break down the task",
                action="analyze_requirements",
                priority="high",
                estimated_effort="15 minutes",
                dependencies=[]
            ),
            PlanStep(
                step_id=2,
                description="Design the solution architecture",
                action="design_architecture",
                priority="high",
                estimated_effort="30 minutes",
                dependencies=[1]
            ),
            PlanStep(
                step_id=3,
                description="Implement the core functionality",
                action="implement_code",
                priority="high",
                estimated_effort="1-2 hours",
                dependencies=[2]
            ),
            PlanStep(
                step_id=4,
                description="Test and validate the implementation",
                action="test_code",
                priority="medium",
                estimated_effort="30 minutes",
                dependencies=[3]
            )
        ]
        return [step.to_dict() for step in steps]
    
    def _create_analysis_plan(self, goal: str) -> List[Dict[str, Any]]:
        """Create a plan for analysis-related goals."""
        steps = [
            PlanStep(
                step_id=1,
                description="Gather relevant data and information",
                action="gather_data",
                priority="high",
                estimated_effort="20 minutes",
                dependencies=[]
            ),
            PlanStep(
                step_id=2,
                description="Process and organize the data",
                action="process_data",
                priority="high",
                estimated_effort="30 minutes",
                dependencies=[1]
            ),
            PlanStep(
                step_id=3,
                description="Perform analysis and extract insights",
                action="analyze_data",
                priority="high",
                estimated_effort="45 minutes",
                dependencies=[2]
            ),
            PlanStep(
                step_id=4,
                description="Present findings and recommendations",
                action="present_results",
                priority="medium",
                estimated_effort="15 minutes",
                dependencies=[3]
            )
        ]
        return [step.to_dict() for step in steps]
    
    def _create_search_plan(self, goal: str) -> List[Dict[str, Any]]:
        """Create a plan for search-related goals."""
        steps = [
            PlanStep(
                step_id=1,
                description="Identify search criteria and keywords",
                action="identify_criteria",
                priority="high",
                estimated_effort="10 minutes",
                dependencies=[]
            ),
            PlanStep(
                step_id=2,
                description="Execute search across relevant sources",
                action="execute_search",
                priority="high",
                estimated_effort="20 minutes",
                dependencies=[1]
            ),
            PlanStep(
                step_id=3,
                description="Filter and rank results",
                action="filter_results",
                priority="medium",
                estimated_effort="15 minutes",
                dependencies=[2]
            ),
            PlanStep(
                step_id=4,
                description="Present relevant findings",
                action="present_findings",
                priority="medium",
                estimated_effort="10 minutes",
                dependencies=[3]
            )
        ]
        return [step.to_dict() for step in steps]
    
    def _create_generic_plan(self, goal: str) -> List[Dict[str, Any]]:
        """Create a generic plan for unspecified goals."""
        steps = [
            PlanStep(
                step_id=1,
                description="Understand the goal and requirements",
                action="understand_goal",
                priority="high",
                estimated_effort="15 minutes",
                dependencies=[]
            ),
            PlanStep(
                step_id=2,
                description="Break down into manageable tasks",
                action="break_down_tasks",
                priority="high",
                estimated_effort="20 minutes",
                dependencies=[1]
            ),
            PlanStep(
                step_id=3,
                description="Execute tasks in order",
                action="execute_tasks",
                priority="high",
                estimated_effort="1 hour",
                dependencies=[2]
            ),
            PlanStep(
                step_id=4,
                description="Verify completion and quality",
                action="verify_completion",
                priority="medium",
                estimated_effort="15 minutes",
                dependencies=[3]
            )
        ]
        return [step.to_dict() for step in steps]

