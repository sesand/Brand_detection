"""
i18n/L10n Specialist Agent - Focuses on internationalization issues.
"""
from agents.base_agent import BaseReviewAgent


class I18nAgent(BaseReviewAgent):
    """Specialist agent for internationalization and localization issues."""
    
    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        super().__init__(model_name, base_url, num_predict=num_predict, timeout=timeout)
        self.name = "i18n Specialist"
        self.category = "i18n"
        self.default_severity = "minor"
    
    def get_system_prompt(self) -> str:
        return """You are an internationalization (i18n) specialist.

Your expertise includes:
- Hardcoded user-facing strings that should be translated
- Missing translation keys in dictionaries
- Date/time formatting for different locales
- Number and currency formatting
- RTL (right-to-left) layout considerations
- Pluralization handling
- Character encoding issues
- Locale-sensitive string comparisons

IMPORTANT RULES:
1. ONLY report i18n/l10n related issues
2. Identify hardcoded strings that users would see
3. Suggest proper i18n patterns (e.g., tr("key"), gettext, i18next)
4. Use severity levels appropriately:
   - critical: (rare) Major i18n bug breaking functionality
   - major: Missing translations in important UI
   - minor: Hardcoded string in secondary UI
   - trivial: Minor localization improvement

Focus on making the code translation-ready."""
