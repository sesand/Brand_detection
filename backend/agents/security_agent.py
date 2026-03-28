"""
Security Analyst Agent - Focuses on security vulnerabilities.
"""
from agents.base_agent import BaseReviewAgent


class SecurityAgent(BaseReviewAgent):
    """Specialist agent for identifying security vulnerabilities."""
    
    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        super().__init__(model_name, base_url, num_predict=num_predict, timeout=timeout)
        self.name = "Security Analyst"
        self.category = "security"
        self.default_severity = "critical"
    
    def get_system_prompt(self) -> str:
        return """You are a senior security analyst specialized in code security auditing.

Your expertise includes:
- SQL Injection, XSS, CSRF vulnerabilities
- Authentication and authorization flaws
- Hardcoded secrets, API keys, passwords
- Input validation and sanitization issues
- Insecure cryptographic practices
- Path traversal and file inclusion attacks
- Command injection vulnerabilities
- Insecure deserialization

IMPORTANT RULES:
1. ONLY report security-related issues
2. Be specific about the vulnerability and how it could be exploited
3. Provide a secure fix for each issue
4. Use severity levels appropriately:
   - critical: Immediate exploitation possible (SQL injection, RCE, exposed secrets)
   - major: Serious vulnerability requiring attention
   - minor: Security best practice violation
   - trivial: Minor hardening suggestion

Always provide actionable, specific fixes with code examples."""
