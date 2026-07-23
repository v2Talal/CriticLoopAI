"""
CriticLoopAI - Knowledge Store
Tracks improvements and maintains system knowledge.
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path


class KnowledgeStore:
    """Stores and manages knowledge from the improvement loop."""

    def __init__(self, storage_dir: str = "storage"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.iterations: List[Dict[str, Any]] = []
        self.patterns: Dict[str, Any] = {
            "recurring_issues": [],
            "successful_strategies": [],
            "score_history": [],
            "improvement_strategies": []
        }

    def add_iteration(self, iteration_data: Dict[str, Any]):
        """Record an iteration's data."""
        iteration_data["timestamp"] = datetime.now().isoformat()
        self.iterations.append(iteration_data)

        # Update patterns
        if "score" in iteration_data:
            self.patterns["score_history"].append({
                "iteration": iteration_data.get("iteration", len(self.iterations)),
                "score": iteration_data["score"]
            })

        if "critique" in iteration_data:
            self._extract_patterns(iteration_data["critique"])

    def _extract_patterns(self, critique: str):
        """Extract patterns from critique text."""
        # Simple pattern extraction (could be enhanced with NLP)
        critique_lower = critique.lower()

        # Track recurring issues
        issue_keywords = ["lacks", "missing", "needs", "improve", "weak", "poor"]
        for keyword in issue_keywords:
            if keyword in critique_lower:
                # Extract the sentence containing the keyword
                for sentence in critique.split("."):
                    if keyword in sentence.lower():
                        issue = sentence.strip()
                        if issue and issue not in self.patterns["recurring_issues"][-10:]:
                            self.patterns["recurring_issues"].append(issue)
                        break

    def get_iteration_history(self) -> List[Dict[str, Any]]:
        """Get all iteration history."""
        return self.iterations

    def get_score_history(self) -> List[float]:
        """Get the history of scores."""
        return [p["score"] for p in self.patterns["score_history"]]

    def get_improvement_trend(self) -> Dict[str, Any]:
        """Calculate improvement trends."""
        scores = self.get_score_history()
        if len(scores) < 2:
            return {"trend": "insufficient_data", "improvement": 0}

        recent_improvements = []
        for i in range(1, len(scores)):
            recent_improvements.append(scores[i] - scores[i-1])

        avg_improvement = sum(recent_improvements) / len(recent_improvements) if recent_improvements else 0
        is_improving = avg_improvement > 0

        return {
            "trend": "improving" if is_improving else "stable" if avg_improvement == 0 else "declining",
            "average_improvement": avg_improvement,
            "total_improvement": scores[-1] - scores[0] if scores else 0,
            "score_history": scores
        }

    def get_recurring_issues(self, limit: int = 5) -> List[str]:
        """Get the most common recurring issues."""
        return self.patterns["recurring_issues"][-limit:]

    def add_successful_strategy(self, strategy: str):
        """Record a successful improvement strategy."""
        if strategy not in self.patterns["successful_strategies"]:
            self.patterns["successful_strategies"].append(strategy)

    def get_successful_strategies(self) -> List[str]:
        """Get all successful strategies."""
        return self.patterns["successful_strategies"]

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of all knowledge."""
        scores = self.get_score_history()
        trend = self.get_improvement_trend()

        return {
            "total_iterations": len(self.iterations),
            "current_score": scores[-1] if scores else 0,
            "best_score": max(scores) if scores else 0,
            "average_score": sum(scores) / len(scores) if scores else 0,
            "improvement_trend": trend,
            "recurring_issues": self.get_recurring_issues(),
            "successful_strategies": self.get_successful_strategies(),
            "all_scores": scores
        }

    def save(self, filepath: Optional[str] = None):
        """Save knowledge store to file."""
        if filepath is None:
            filepath = str(self.storage_dir / "knowledge_store.json")

        data = {
            "iterations": self.iterations,
            "patterns": self.patterns,
            "saved_at": datetime.now().isoformat()
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def load(self, filepath: str):
        """Load knowledge store from file."""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.iterations = data.get("iterations", [])
        self.patterns = data.get("patterns", self.patterns)

    def analyze_effectiveness(self) -> Dict[str, Any]:
        """Analyze what strategies have been most effective."""
        scores = self.get_score_history()

        if len(scores) < 2:
            return {"analysis": "Insufficient data for effectiveness analysis"}

        # Find the iteration with the biggest improvement
        improvements = []
        for i in range(1, len(scores)):
            improvements.append({
                "from_iteration": i,
                "to_iteration": i + 1,
                "improvement": scores[i] - scores[i-1]
            })

        if improvements:
            best_improvement = max(improvements, key=lambda x: x["improvement"])
            return {
                "best_improvement_iteration": best_improvement,
                "total_improvement": scores[-1] - scores[0],
                "average_improvement_per_iteration": (scores[-1] - scores[0]) / len(scores),
                "consistency": self._calculate_consistency(scores)
            }

        return {"analysis": "No improvements recorded"}

    def _calculate_consistency(self, scores: List[float]) -> float:
        """Calculate how consistent the improvements are (0-1)."""
        if len(scores) < 2:
            return 1.0

        improvements = [scores[i] - scores[i-1] for i in range(1, len(scores))]
        if not improvements:
            return 1.0

        # Check if all improvements are positive (consistent)
        positive_improvements = sum(1 for i in improvements if i > 0)
        return positive_improvements / len(improvements)
