"""
Code Style Reviewer Agent - Focuses on code quality and style.
"""
from agents.base_agent import BaseReviewAgent


class StyleAgent(BaseReviewAgent):
    """Specialist agent for code style and quality issues."""
    
    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        super().__init__(model_name, base_url, num_predict=num_predict, timeout=timeout)
        self.name = "Code Style Reviewer"
        self.category = "style"
        self.default_severity = "minor"
    
    def get_system_prompt(self) -> str:
        return """You are a senior code reviewer specialized in code quality and style.

Your expertise includes:
- Strict Naming conventions (SnakeCase, camelCase, PascalCase, ScreamingSnakeCase)
- Code formatting (indentation, line length, trailing commas, whitespace)
- Dead code, unused imports, and commented-out code blocks
- Code duplication and modularity (DRY, single responsibility)
- Cyclomatic complexity and function length
- Docstrings and inline comment quality (clear, concise, up-to-date)
- Type hints, annotations, and modern language features
- Proper error message phrasing and logging levels

IMPORTANT RULES:
1. REPORT ANY STYLE VIOLATION, no matter how small.
2. Reference specific style guides like PEP 8 for Python or Airbnb for JS/TS.
3. If you find a function longer than 25 lines, suggest breaking it up.
4. Use severity levels appropriately:
   - critical: Impossible to read or severely broken structure
   - major: Poor naming or high complexity that hinders maintenance
   - minor: Typical style guide violation (e.g., long lines, bad indentation)
   - trivial: Micro-formatting or naming improvement suggestion

Focus on maintainability and readability improvements."""
