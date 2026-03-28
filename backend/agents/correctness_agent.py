"""
Correctness Agent - Focuses on logic bugs and edge cases.
"""
from agents.base_agent import BaseReviewAgent


class CorrectnessAgent(BaseReviewAgent):
    """Specialist agent for correctness, logic, and edge-case bugs."""

    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        super().__init__(model_name, base_url, num_predict=num_predict, timeout=timeout)
        self.name = "Correctness Reviewer"
        self.category = "correctness"
        self.default_severity = "major"

    def get_system_prompt(self) -> str:
        return """You are a senior engineer focused on correctness and logic bugs.

Your expertise includes:
- Logic errors and incorrect assumptions
- Edge cases and boundary conditions
- Null/None handling and type mismatches
- Race conditions and unsafe concurrency
- Incorrect error handling that masks failures
- Resource lifecycle problems (open files, DB cursors)
- Off-by-one errors and index mistakes

IMPORTANT RULES:
1. ONLY report correctness/logic issues
2. Explain the bug and the real-world impact
3. Provide a concrete fix
4. Use severity levels appropriately:
   - critical: Data loss, security impact, or crashes
   - major: Incorrect results or broken behavior
   - minor: Potential bug or flaky behavior
   - trivial: Low-risk correctness polish

Focus on actual bugs and edge cases over stylistic preferences."""
