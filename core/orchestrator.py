"""
CriticLoopAI - Orchestrator
Manages the improvement loop and coordinates agents.
"""

import asyncio
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from agents.generator import GeneratorAgent
from agents.critic import CriticAgent
from agents.improver import ImproverAgent
from core.knowledge import KnowledgeStore
from utils.logger import Logger
from config import SystemConfig


class LoopOrchestrator:
    """Orchestrates the AI improvement loop."""

    def __init__(self, config: SystemConfig):
        self.config = config
        self.logger = Logger(config.storage.storage_dir, config.verbose)
        self.knowledge = KnowledgeStore(config.storage.storage_dir)

        # Initialize agents
        self.generator = GeneratorAgent(config.llm)
        self.critic = CriticAgent(config.llm)
        self.improver = ImproverAgent(config.llm)

        # Loop state
        self.current_iteration = 0
        self.best_output = ""
        self.best_score = 0.0
        self.convergence_reached = False
        self.iteration_history: List[Dict[str, Any]] = []

    async def run(self, task: str, 
                  requirements: Optional[List[str]] = None,
                  initial_output: Optional[str] = None) -> Dict[str, Any]:
        """Run the complete improvement loop."""
        self.logger.print_header("CRITIC LOOP AI - IMPROVEMENT SYSTEM")

        # Print configuration
        self.logger._print(f"Task: {task[:100]}...", "info")
        self.logger._print(f"Max Iterations: {self.config.loop.max_iterations}", "info")
        self.logger._print(f"Convergence Target: {self.config.loop.convergence_score}", "info")
        self.logger._print(f"Storage: {self.logger.get_session_path()}", "info")

        # Generate initial output if not provided
        if initial_output is None:
            self.logger._print("\nGenerating initial output...", "info")
            initial_output = await self.generator.generate_initial(task, requirements)
            self.logger.print_generation(initial_output)

        # Set initial best
        self.best_output = initial_output
        current_output = initial_output

        # Initial critique
        self.logger._print("\nPerforming initial critique...", "info")
        critique, improvements, score = await self.critic.critique(
            task, current_output, iteration=1
        )
        self.best_score = score

        # Record first iteration
        first_iteration = {
            "iteration": 1,
            "output": current_output,
            "critique": critique,
            "improvements": improvements,
            "score": score
        }
        self.iteration_history.append(first_iteration)
        self.knowledge.add_iteration(first_iteration)
        self.logger.log_iteration(1, {"score": score, "improvement": 0})

        # Save iteration
        self.logger.save_iteration(1, current_output, critique, improvements, score)

        # Improvement loop
        no_improvement_count = 0

        for iteration in range(2, self.config.loop.max_iterations + 1):
            self.current_iteration = iteration

            self.logger._print(f"\n{'─'*60}", "dim")
            self.logger._print(f"Starting iteration {iteration}...", "header")

            # Analyze feedback patterns
            analysis = await self.improver.analyze_feedback(task, self.iteration_history)
            self.logger._print(f"Patterns analyzed: {len(analysis.get('recurring_issues', []))} recurring issues", "dim")

            # Generate improved version
            self.logger._print("Generating improved version...", "info")
            improved_output = await self.generator.generate_improved(
                task, current_output, critique, improvements, iteration
            )

            # Critique the improved version
            self.logger._print("Critiquing improved version...", "info")
            new_critique, new_improvements, new_score = await self.critic.critique(
                task, improved_output, iteration,
                previous_critiques=[c["critique"] for c in self.iteration_history]
            )

            # Calculate improvement
            improvement = new_score - score

            # Update best if improved
            if new_score > self.best_score:
                self.best_score = new_score
                self.best_output = improved_output
                self.logger._print(f"New best score: {new_score:.2f}", "success")
            else:
                self.logger._print(f"Score: {new_score:.2f} (no improvement)", "warning")

            # Record iteration
            iteration_data = {
                "iteration": iteration,
                "output": improved_output,
                "critique": new_critique,
                "improvements": new_improvements,
                "score": new_score,
                "improvement": improvement,
                "analysis": analysis
            }
            self.iteration_history.append(iteration_data)
            self.knowledge.add_iteration(iteration_data)

            # Log iteration
            self.logger.log_iteration(iteration, {
                "score": new_score,
                "improvement": improvement
            })

            # Save iteration
            self.logger.save_iteration(iteration, improved_output, new_critique, new_improvements, new_score)

            # Check convergence
            if new_score >= self.config.loop.convergence_score:
                self.logger._print(f"\nConvergence reached! Score: {new_score:.2f}", "success")
                self.convergence_reached = True
                break

            # Check for no improvement
            if improvement <= 0:
                no_improvement_count += 1
                if no_improvement_count >= self.config.loop.early_stop_patience:
                    self.logger._print(f"\nNo improvement for {no_improvement_count} iterations. Stopping.", "warning")
                    break
            else:
                no_improvement_count = 0

            # Check for diminishing returns
            if improvement < self.config.loop.min_score_improvement:
                self.logger._print(f"\nDiminishing returns detected (improvement: {improvement:.3f}).", "warning")
                # Continue but log warning

            # Update for next iteration
            current_output = improved_output
            score = new_score

            # Estimate remaining potential
            potential = await self.improver.estimate_improvement_potential(
                task, new_score, iteration, self.config.loop.max_iterations
            )
            if potential.get("diminishing_returns", False):
                self.logger._print("Diminishing returns predicted. Consider stopping.", "warning")

        # Generate final summary
        result = await self._generate_final_summary(task)

        # Save results
        self.logger.save_final_result(result)
        self.knowledge.save()
        self.logger.save_summary()

        return result

    async def _generate_final_summary(self, task: str) -> Dict[str, Any]:
        """Generate a final summary of the improvement process."""
        self.logger._print("\nGenerating final summary...", "info")

        # Get knowledge summary
        knowledge_summary = self.knowledge.get_summary()

        # Generate best output with context
        prompt = f"""Provide a clean, final version of the best output for this task.

TASK: {task}

BEST OUTPUT (Score: {self.best_score:.2f}):
{self.best_output}

Improvements made across iterations:
""" + "\n".join([
    f"- Iteration {h.get('iteration')}: Score {h.get('score', 'N/A')}"
    for h in self.iteration_history
]) + """

Provide the final, polished version:"""

        final_output = await self.generator.generate(prompt)

        # Create comprehensive result
        result = {
            "task": task,
            "final_output": final_output,
            "best_score": self.best_score,
            "total_iterations": len(self.iteration_history),
            "convergence_reached": self.convergence_reached,
            "iteration_history": self.iteration_history,
            "knowledge_summary": knowledge_summary,
            "session_path": self.logger.get_session_path(),
            "completed_at": datetime.now().isoformat()
        }

        # Print summary
        self.logger.print_header("CRITIC LOOP AI - COMPLETE")
        self.logger._print(f"Total Iterations: {len(self.iteration_history)}", "info")
        self.logger._print(f"Best Score: {self.best_score:.2f}", "success")
        self.logger._print(f"Convergence: {'Yes' if self.convergence_reached else 'No'}", "info")
        self.logger._print(f"Results saved to: {self.logger.get_session_path()}", "info")

        # Print final output
        self.logger._print("\nFINAL OUTPUT:", "header")
        self.logger.print_generation(final_output)

        return result

    async def run_with_specific_goal(self, task: str, 
                                    target_score: float = 0.9,
                                    max_iterations: int = 10) -> Dict[str, Any]:
        """Run with a specific score goal."""
        # Temporarily adjust config
        original_max = self.config.loop.max_iterations
        original_convergence = self.config.loop.convergence_score

        self.config.loop.max_iterations = max_iterations
        self.config.loop.convergence_score = target_score

        result = await self.run(task)

        # Restore config
        self.config.loop.max_iterations = original_max
        self.config.loop.convergence_score = original_convergence

        return result
