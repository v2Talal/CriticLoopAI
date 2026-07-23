"""
CriticLoopAI - Improver Agent
Synthesizes feedback and creates enhancement strategies.
"""

import json
from typing import Any, Dict, List, Optional
from agents.base_agent import BaseAgent
from config import AgentConfig, LLMConfig


class ImproverAgent(BaseAgent):
    """Agent responsible for synthesizing feedback and creating improvements."""

    def __init__(self, llm_config: LLMConfig):
        config = AgentConfig(
            name="Improver",
            system_prompt="",  # Will be set dynamically
            temperature=0.5,  # Balanced between creative and precise
        )
        super().__init__(config, llm_config)

    def get_system_prompt(self) -> str:
        return """You are an expert AI Improver agent. Your role is to synthesize feedback from critics and create strategic enhancement plans.

Key principles:
1. Prioritize improvements by impact and feasibility
2. Maintain coherence while making changes
3. Build on strengths while fixing weaknesses
4. Create actionable, specific improvement steps
5. Track patterns across iterations

When improving:
1. Analyze all feedback holistically
2. Identify root causes, not just symptoms
3. Create a structured improvement plan
4. Ensure changes work together synergistically
5. Maintain the core quality while enhancing weak areas"""

    async def analyze_feedback(self, task: str, 
                              iteration_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze feedback patterns across iterations."""
        history_text = "\n\n".join([
            f"--- Iteration {h.get('iteration', i+1)} ---\n"
            f"Score: {h.get('score', 'N/A')}\n"
            f"Critique: {h.get('critique', 'N/A')}\n"
            f"Key Improvements: {', '.join(h.get('improvements', [])[:3])}"
            for i, h in enumerate(iteration_history)
        ])

        prompt = f"""Analyze the feedback patterns across multiple iterations.

TASK:
{task}

ITERATION HISTORY:
{history_text}

Provide your analysis in JSON format:
{{
    "recurring_issues": ["issue1", "issue2"],
    "improving_areas": ["area1", "area2"],
    "persistent_problems": ["problem1"],
    "score_trend": "improving/stable/declining",
    "recommendations": [
        {{"priority": 1, "action": "...", "reasoning": "..."}}
    ],
    "convergence_assessment": "close/medium/far"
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
            return {
                "recurring_issues": [],
                "improving_areas": [],
                "recommendations": []
            }

    async def create_enhancement_strategy(self, task: str, 
                                         current_output: str,
                                         critique: str,
                                         improvements: List[str],
                                         analysis: Dict[str, Any]) -> str:
        """Create a comprehensive enhancement strategy."""
        prompt = f"""Create a detailed enhancement strategy for the next iteration.

TASK:
{task}

CURRENT OUTPUT:
{current_output}

CRITIQUE:
{critique}

SUGGESTED IMPROVEMENTS:
""" + "\n".join(f"- {imp}" for imp in improvements) + f"""

PATTERN ANALYSIS:
{json.dumps(analysis, indent=2)}

Create a strategic enhancement plan:
1. What specific changes to make
2. How to maintain what's working
3. What new elements to add
4. How to ensure coherence across changes

Provide the enhanced output that incorporates all improvements strategically:"""

        return await self.generate(prompt)

    async def synthesize_improvements(self, 
                                     improvements_from_critique: List[str],
                                     analysis_recommendations: List[Dict[str, Any]],
                                     iteration: int) -> List[str]:
        """Synthesize and prioritize improvements from multiple sources."""
        prompt = f"""Synthesize improvements from multiple sources into a prioritized list.

IMPROVEMENTS FROM CRITIQUE:
""" + "\n".join(f"- {imp}" for imp in improvements_from_critique) + f"""

ANALYSIS RECOMMENDATIONS:
""" + "\n".join(
    f"- [{r.get('priority', '?')}] {r.get('action', 'N/A')}: {r.get('reasoning', '')}"
    for r in analysis_recommendations
) + f"""

ITERATION: {iteration}

Create a prioritized list of improvements that:
1. Addresses the most critical issues first
2. Builds on successful patterns
3. Avoids redundant efforts
4. Is achievable in a single iteration

Return ONLY a JSON array of improvement strings, prioritized by importance:
["improvement 1", "improvement 2", ...]"""

        response = await self.generate(prompt)

        try:
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]

            result = json.loads(json_str.strip())
            if isinstance(result, list):
                return result
            return improvements_from_critique
        except (json.JSONDecodeError, IndexError):
            return improvements_from_critique

    async def estimate_improvement_potential(self, task: str,
                                            current_score: float,
                                            iteration: int,
                                            max_iterations: int) -> Dict[str, Any]:
        """Estimate potential for further improvement."""
        prompt = f"""Estimate the improvement potential for subsequent iterations.

TASK: {task}
CURRENT SCORE: {current_score:.2f}
ITERATION: {iteration}
MAX ITERATIONS: {max_iterations}

Provide your estimation in JSON format:
{{
    "estimated_final_score": 0.92,
    "improvement_potential": "high/medium/low",
    "diminishing_returns": true/false,
    "recommended_iterations_remaining": 2,
    "confidence": 0.85,
    "reasoning": "..."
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
            return {
                "estimated_final_score": min(current_score + 0.1, 1.0),
                "improvement_potential": "medium",
                "recommended_iterations_remaining": max_iterations - iteration
            }
