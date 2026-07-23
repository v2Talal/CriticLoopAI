"""
CriticLoopAI - Logging Utilities
"""

import os
import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path


class Logger:
    """Advanced logger for the CriticLoopAI system."""

    def __init__(self, storage_dir: str = "storage", verbose: bool = True):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.verbose = verbose
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir = self.storage_dir / self.session_id
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.logs: List[Dict[str, Any]] = []
        self._print(f"Session started: {self.session_id}", "info")

    def _print(self, message: str, level: str = "info"):
        """Print message to console."""
        if not self.verbose:
            return

        colors = {
            "info": "\033[36m",    # Cyan
            "success": "\033[32m", # Green
            "warning": "\033[33m", # Yellow
            "error": "\033[31m",   # Red
            "header": "\033[35m",  # Magenta
            "dim": "\033[90m",     # Gray
        }
        reset = "\033[0m"
        color = colors.get(level, "")
        prefix = {
            "info": "  ",
            "success": "✓ ",
            "warning": "⚠ ",
            "error": "✗ ",
            "header": "▶ ",
            "dim": "  ",
        }.get(level, "  ")

        print(f"{color}{prefix}{message}{reset}")

    def log_iteration(self, iteration: int, data: Dict[str, Any]):
        """Log an iteration of the loop."""
        log_entry = {
            "iteration": iteration,
            "timestamp": datetime.now().isoformat(),
            **data
        }
        self.logs.append(log_entry)

        # Print iteration summary
        self._print(f"\n{'='*60}", "dim")
        self._print(f"ITERATION {iteration}", "header")
        self._print(f"{'='*60}", "dim")

        if "score" in data:
            score = data["score"]
            self._print(f"Score: {score:.2f}/1.00", "info")

        if "improvement" in data:
            improvement = data["improvement"]
            if improvement > 0:
                self._print(f"Improvement: +{improvement:.2f}", "success")
            elif improvement < 0:
                self._print(f"Change: {improvement:.2f}", "warning")
            else:
                self._print("No improvement", "dim")

    def save_iteration(self, iteration: int, generation: str, 
                      critique: str, improvements: List[str], score: float):
        """Save iteration results to file."""
        iteration_file = self.session_dir / f"iteration_{iteration}.json"
        data = {
            "iteration": iteration,
            "timestamp": datetime.now().isoformat(),
            "generation": generation,
            "critique": critique,
            "improvements": improvements,
            "score": score
        }
        with open(iteration_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def save_final_result(self, result: Dict[str, Any]):
        """Save the final result as JSON and readable Markdown."""
        # Save JSON for developers
        final_file = self.session_dir / "final_result.json"
        with open(final_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        # Save Markdown for users (human-readable)
        md_file = self.session_dir / "final_output.md"
        with open(md_file, "w", encoding="utf-8") as f:
            f.write(f"# Final Output\n\n")
            f.write(f"**Task:** {result.get('task', 'N/A')}\n\n")
            f.write(f"**Score:** {result.get('best_score', 0):.2f}/1.00\n\n")
            f.write(f"**Iterations:** {result.get('total_iterations', 0)}\n\n")
            f.write(f"---\n\n")
            f.write(result.get("final_output", ""))

        # Save readable session summary
        summary_md = self.session_dir / "session_summary.md"
        with open(summary_md, "w", encoding="utf-8") as f:
            f.write(f"# Session Summary\n\n")
            f.write(f"| Field | Value |\n")
            f.write(f"|-------|-------|\n")
            f.write(f"| Task | {result.get('task', 'N/A')} |\n")
            f.write(f"| Final Score | {result.get('best_score', 0):.2f}/1.00 |\n")
            f.write(f"| Total Iterations | {result.get('total_iterations', 0)} |\n")
            f.write(f"| Convergence | {'Yes' if result.get('convergence_reached') else 'No'} |\n")
            f.write(f"| Completed | {result.get('completed_at', 'N/A')} |\n\n")

            # Score progression
            f.write(f"## Score Progression\n\n")
            f.write(f"| Iteration | Score | Change |\n")
            f.write(f"|-----------|-------|--------|\n")
            for h in result.get("iteration_history", []):
                change = h.get("improvement", 0)
                change_str = f"+{change:.2f}" if change > 0 else f"{change:.2f}" if change < 0 else "---"
                f.write(f"| {h.get('iteration', '?')} | {h.get('score', 0):.2f} | {change_str} |\n")
            f.write(f"\n")

            # Key improvements per iteration
            f.write(f"## Key Improvements Applied\n\n")
            for h in result.get("iteration_history", []):
                f.write(f"### Iteration {h.get('iteration', '?')} (Score: {h.get('score', 0):.2f})\n\n")
                improvements = h.get("improvements", [])
                if improvements:
                    for imp in improvements:
                        f.write(f"- {imp}\n")
                f.write(f"\n")

        self._print(f"\nResults saved to: {self.session_dir}", "success")
        self._print(f"  - final_output.md    (readable output)", "dim")
        self._print(f"  - session_summary.md (session overview)", "dim")
        self._print(f"  - final_result.json  (raw data)", "dim")

    def save_summary(self):
        """Save session summary."""
        summary_file = self.session_dir / "summary.json"
        summary = {
            "session_id": self.session_id,
            "total_iterations": len(self.logs),
            "iterations": self.logs,
            "completed_at": datetime.now().isoformat()
        }
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    def print_header(self, text: str):
        """Print a formatted header."""
        if not self.verbose:
            return
        width = 60
        print(f"\n{'='*width}")
        print(f"{'':^{width}}")
        print(f"{text:^{width}}")
        print(f"{'':^{width}}")
        print(f"{'='*width}\n")

    def print_agent_action(self, agent_name: str, action: str):
        """Print agent action."""
        self._print(f"[{agent_name}] {action}", "dim")

    def print_generation(self, text: str):
        """Print generated text."""
        if not self.verbose:
            return
        print(f"\n{'─'*40}")
        print(text)
        print(f"{'─'*40}")

    def get_session_path(self) -> str:
        """Get the session directory path."""
        return str(self.session_dir)
