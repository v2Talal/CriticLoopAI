"""
CriticLoopAI - Critic Agent
Analyzes and evaluates outputs, providing detailed feedback.
"""

import json
from typing import Any, Dict, List, Optional, Tuple
from agents.base_agent import BaseAgent
from config import AgentConfig, LLMConfig


class CriticAgent(BaseAgent):
    """Agent responsible for critiquing and evaluating outputs."""

    def __init__(self, llm_config: LLMConfig):
        config = AgentConfig(
            name="Critic",
            system_prompt="",  # Will be set dynamically
            temperature=0.3,  # Lower temperature for more precise evaluation
        )
        super().__init__(config, llm_config)

    def get_system_prompt(self) -> str:
        return """You are an expert AI Critic agent. Your role is to thoroughly analyze and evaluate outputs, providing constructive and actionable feedback.

Key principles:
1. Be thorough but constructive in your critique
2. Provide specific, actionable suggestions
3. Score fairly based on clear criteria
4. Identify both strengths and weaknesses
5. Prioritize improvements by impact

Evaluation criteria:
- Accuracy: Is the information correct and factual?
- Completeness: Does it fully address the task?
- Clarity: Is it well-organized and easy to understand?
- Depth: Does it provide sufficient detail?
- Creativity: Does it offer unique insights or approaches?
- Usability: Is it practical and actionable?

When critiquing:
1. Start with what works well
2. Identify specific issues with examples
3. Suggest concrete improvements
4. Provide a score from 0.0 to 1.0
5. Explain your scoring rationale"""

    async def critique(self, task: str, output: str, 
                      iteration: int = 1,
                      previous_critiques: Optional[List[str]] = None) -> Tuple[str, List[str], float]:
        """Critique an output and return feedback, improvements, and score."""
        prompt = f"""Analyze the following output for the given task.

TASK:
{task}

OUTPUT TO CRITIQUE:
{output}

ITERATION: {iteration}"""

        if previous_critiques:
            prompt += f"""

PREVIOUS CRITIQUES (to track improvement):
""" + "\n".join(f"- {c}" for c in previous_critiques[-3:])  # Last 3 critiques

        prompt += """

Provide your analysis in the following JSON format:
{
    "critique": "Your detailed critique analysis...",
    "strengths": ["strength 1", "strength 2"],
    "weaknesses": ["weakness 1", "weakness 2"],
    "improvements": [
        "Specific improvement suggestion 1",
        "Specific improvement suggestion 2",
        "Specific improvement suggestion 3"
    ],
    "score": 0.75,
    "score_breakdown": {
        "accuracy": 0.8,
        "completeness": 0.7,
        "clarity": 0.8,
        "depth": 0.7,
        "creativity": 0.6,
        "usability": 0.75
    }
}

IMPORTANT: Return ONLY the JSON object, no additional text."""

        response = await self.generate(prompt)

        try:
            # Extract JSON from response
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]

            result = json.loads(json_str.strip())

            critique = result.get("critique", "")
            improvements = result.get("improvements", [])
            score = result.get("score", 0.5)

            return critique, improvements, score

        except (json.JSONDecodeError, IndexError):
            # Fallback if JSON parsing fails
            return response, ["Please refine the output based on the critique"], 0.5

    async def compare_outputs(self, task: str, 
                             output1: str, output2: str) -> Dict[str, Any]:
        """Compare two outputs and determine which is better."""
        prompt = f"""Compare these two outputs for the given task and determine which is better.

TASK:
{task}

OUTPUT 1:
{output1}

OUTPUT 2:
{output2}

Provide your comparison in JSON format:
{{
    "winner": 1 or 2,
    "reasoning": "Why the winner is better...",
    "output1_score": 0.75,
    "output2_score": 0.85,
    "comparison": {{
        "accuracy": {{"1": 0.8, "2": 0.9}},
        "completeness": {{"1": 0.7, "2": 0.85}},
        "clarity": {{"1": 0.8, "2": 0.8}}
    }}
}}

IMPORTANT: Return ONLY the JSON object."""

        response = await self.generate(prompt)

        try:
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]

            return json.loads(json_str.strip())
        except (json.JSONDecodeError, IndexError):
            return {"winner": 1, "reasoning": "Unable to parse comparison"}

    async def generate_improvement_plan(self, task: str, output: str,
                                       critique: str, 
                                       improvements: List[str]) -> str:
        """Generate a structured plan for improvements."""
        prompt = f"""Create a prioritized improvement plan based on the critique.

TASK:
{task}

CURRENT OUTPUT:
{output}

CRITIQUE:
{critique}

SUGGESTED IMPROVEMENTS:
""" + "\n".join(f"{i+1}. {imp}" for i, imp in enumerate(improvements)) + """

Create a structured plan:
{
    "priority_fixes": [
        {"issue": "...", "solution": "...", "impact": "high/medium/low"}
    ],
    "enhancements": [
        {"area": "...", "improvement": "...", "effort": "easy/medium/hard"}
    ],
    "estimated_final_score": 0.85,
    "key_focus_areas": ["area1", "area2"]
}

IMPORTANT: Return ONLY the JSON object."""

        response = await self.generate(prompt)
        return response
