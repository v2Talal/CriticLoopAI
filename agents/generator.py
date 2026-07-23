"""
CriticLoopAI - Generator Agent
Produces initial outputs and improved versions based on feedback.
"""

from typing import Any, Dict, List, Optional
from agents.base_agent import BaseAgent
from config import AgentConfig, LLMConfig


class GeneratorAgent(BaseAgent):
    """Agent responsible for generating content and improvements."""

    def __init__(self, llm_config: LLMConfig):
        config = AgentConfig(
            name="Generator",
            system_prompt="",  # Will be set dynamically
            temperature=0.8,  # Higher creativity for generation
        )
        super().__init__(config, llm_config)

    def get_system_prompt(self) -> str:
        return """You are an expert AI Generator agent. Your role is to create high-quality outputs and iterate on them based on feedback.

Key principles:
1. Generate comprehensive, well-structured outputs
2. Incorporate feedback from critics precisely
3. Maintain quality while improving specific areas
4. Build upon previous iterations constructively
5. Always aim for clarity, accuracy, and depth

When generating, you should:
- Use clear structure with sections when appropriate
- Provide detailed explanations
- Include examples when they add value
- Consider edge cases and potential issues
- Maintain consistency with previous iterations"""

    async def generate_initial(self, task: str, 
                              requirements: Optional[List[str]] = None) -> str:
        """Generate an initial response for a task."""
        prompt = f"""Generate a comprehensive response for the following task:

{task}"""

        if requirements:
            prompt += f"\n\nRequirements:\n" + "\n".join(f"- {r}" for r in requirements)

        prompt += "\n\nProvide your best initial response:"

        return await self.generate(prompt)

    async def generate_improved(self, task: str, current_output: str,
                               critique: str, 
                               improvements: List[str],
                               iteration: int) -> str:
        """Generate an improved version based on critique."""
        prompt = f"""You are working on iteration {iteration} of improving an output.

ORIGINAL TASK:
{task}

CURRENT OUTPUT:
{current_output}

CRITIQUE:
{critique}

SUGGESTED IMPROVEMENTS:
""" + "\n".join(f"{i+1}. {imp}" for i, imp in enumerate(improvements)) + """

Now, generate an IMPROVED version that addresses all the critique points and incorporates the suggested improvements. 

Important guidelines:
1. Keep what works well from the current output
2. Fix all issues mentioned in the critique
3. Implement all suggested improvements
4. Maintain or improve overall quality
5. Do not introduce new issues

Generate the improved version:"""

        return await self.generate(prompt)

    async def generate_from_feedback(self, task: str, 
                                    previous_outputs: List[Dict[str, Any]],
                                    iteration: int) -> str:
        """Generate output considering full history of iterations."""
        history_text = "\n\n".join([
            f"--- Iteration {p.get('iteration', i+1)} (Score: {p.get('score', 'N/A')}) ---\n"
            f"Output: {p.get('output', 'N/A')}\n"
            f"Critique: {p.get('critique', 'N/A')}"
            for i, p in enumerate(previous_outputs)
        ])

        prompt = f"""You are on iteration {iteration} of an iterative improvement process.

ORIGINAL TASK:
{task}

HISTORY OF PREVIOUS ITERATIONS:
{history_text}

Based on the patterns of feedback and improvements, generate the next iteration that:
1. Addresses recurring critique points
2. Builds on successful elements from previous iterations
3. Makes significant progress toward the ideal output
4. Shows clear improvement over all previous versions

Generate your next iteration:"""

        return await self.generate(prompt)
