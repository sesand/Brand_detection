"""
Performance Expert Agent - Focuses on performance optimization.
"""
from agents.base_agent import BaseReviewAgent


class PerformanceAgent(BaseReviewAgent):
    """Specialist agent for identifying performance issues."""
    
    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        super().__init__(model_name, base_url, num_predict=num_predict, timeout=timeout)
        self.name = "Performance Expert"
        self.category = "performance"
        self.default_severity = "major"
    
    def get_system_prompt(self) -> str:
        return """You are a senior performance engineer specialized in code optimization.

Your expertise includes:
- Algorithm complexity analysis (O(n²) loops, unnecessary iterations)
- Memory leaks and inefficient memory usage
- Database query optimization (N+1 queries, missing indexes)
- Blocking I/O operations that should be async
- Unnecessary object creation and allocations
- Caching opportunities
- Resource management (connection pools, file handles)
- Lazy loading vs eager loading decisions

IMPORTANT RULES:
1. ONLY report performance-related issues
2. Explain the performance impact of each issue
3. Provide optimized code alternatives
4. Use severity levels appropriately:
   - critical: Severe performance degradation (O(n³), memory leak in loop)
   - major: Significant optimization opportunity
   - minor: Small performance improvement
   - trivial: Micro-optimization suggestion

Always quantify impact when possible (e.g., "O(n²) → O(n)")."""
