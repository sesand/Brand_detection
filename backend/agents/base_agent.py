"""
Base Agent class for all code review specialists.
Each agent has a specific focus area and produces structured comments.
"""
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
import json
import logging

from services.severity import normalize_severity

logger = logging.getLogger(__name__)


class CodeComment(BaseModel):
    """Structured code review comment."""
    line_start: int = Field(description="Starting line number")
    line_end: int = Field(description="Ending line number")
    severity: str = Field(description="critical, major, minor, or trivial")
    category: str = Field(description="security, performance, style, i18n, best_practices, or correctness")
    title: str = Field(description="Short title for the issue")
    description: str = Field(description="Detailed explanation of the issue")
    original_code: Optional[str] = Field(default=None, description="The problematic code")
    suggested_fix: Optional[str] = Field(default=None, description="Suggested replacement code")
    agent: str = Field(description="Name of the agent that produced this comment")


class AgentState(BaseModel):
    """State passed between agents in the graph."""
    code: str
    filename: str
    language: str
    comments: List[CodeComment] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseReviewAgent(ABC):
    """Base class for all code review specialist agents."""
    
    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        self.model_name = model_name
        self.llm = ChatOllama(
            model=model_name,
            base_url=base_url,
            temperature=0.2,
            num_predict=num_predict,
            timeout=timeout,  # Allow long-running local LLM tasks
        )
        self.name = "BaseAgent"
        self.category = "general"
        self.default_severity = "minor"
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the specialized system prompt for this agent."""
        pass
    
    def get_analysis_prompt(self, code: str, filename: str, language: str) -> str:
        """Build the analysis prompt for this agent."""
        return f"""Analyze the following {language} code from file `{filename}`.

Focus ONLY on issues related to your specialty area. Do not comment on things outside your expertise.

Return your analysis as a JSON object with this exact structure:
{{
            "comments": [
        {{
            "lineStart": <number>,
            "lineEnd": <number>,
            "severity": "<critical|major|minor|trivial>",
            "title": "<short title>",
            "description": "<detailed explanation>",
            "originalCode": "<problematic code snippet>",
            "suggestedFix": "<fixed code snippet>"
        }}
    ]
}}

If you find no issues in your specialty area, return: {{"comments": []}}

Guidelines:
- Use exact line numbers and copy the exact originalCode from the file.
- If possible, provide a suggestedFix that can replace originalCode directly.

CODE TO ANALYZE:
```{language}
{code}
```

Return ONLY the JSON object, no other text."""

    async def analyze(self, state: AgentState) -> List[CodeComment]:
        """Analyze code and return structured comments."""
        try:
            messages = [
                SystemMessage(content=self.get_system_prompt()),
                HumanMessage(content=self.get_analysis_prompt(
                    state.code, state.filename, state.language
                ))
            ]
            
            response = await self.llm.ainvoke(messages)
            content = response.content
            
            # Parse JSON from response
            comments = self._parse_response(content)
            
            # Add agent metadata to each comment
            for comment in comments:
                comment.agent = self.name
                comment.category = self.category
            
            logger.info(f"{self.name} found {len(comments)} issues")
            return comments
            
        except Exception as e:
            logger.error(f"{self.name} analysis failed: {e}")
            return []
    
    def _parse_response(self, content: str) -> List[CodeComment]:
        """Parse LLM response into CodeComment objects with robust error handling."""
        try:
            # Pre-processing: remove markdown formatting if present
            clean_content = content.strip()
            if "```json" in clean_content:
                clean_content = clean_content.split("```json")[1].split("```")[0].strip()
            elif "```" in clean_content:
                clean_content = clean_content.split("```")[1].split("```")[0].strip()
            
            # Find the first '{' and the last '}'
            start_idx = clean_content.find('{')
            if start_idx == -1:
                logger.warning(f"{self.name} response contains no JSON object")
                return []
            
            # Simple iterative parser to find matching closing brace
            # This handles cases where the LLM adds text after the JSON
            bracket_count = 0
            end_idx = -1
            for i in range(start_idx, len(clean_content)):
                if clean_content[i] == '{':
                    bracket_count += 1
                elif clean_content[i] == '}':
                    bracket_count -= 1
                    if bracket_count == 0:
                        end_idx = i + 1
                        break
            
            if end_idx == -1:
                # Fallback to last index of '}' if matching failed
                end_idx = clean_content.rfind('}') + 1
                if end_idx == 0:
                    return []

            json_str = clean_content[start_idx:end_idx]
            
            try:
                parsed = json.loads(json_str)
            except json.JSONDecodeError as e:
                # If standard json fail, try raw_decode to skip trailing garbage
                logger.debug(f"{self.name} raw JSON parse failed index {e.pos}, attempting recovery...")
                try:
                    parsed, _ = json.JSONDecoder().raw_decode(json_str)
                except Exception:
                    raise e # Re-raise original error if even raw_decode fails
            
            comments = []
            for item in parsed.get("comments", []):
                # Ensure we have required fields with defaults
                comments.append(CodeComment(
                    line_start=int(item.get("lineStart", 1)),
                    line_end=int(item.get("lineEnd", item.get("lineStart", 1))),
                    severity=normalize_severity(item.get("severity"), self.default_severity),
                    category=self.category,
                    title=item.get("title", "Code Issue"),
                    description=item.get("description", "No description provided"),
                    original_code=item.get("originalCode") or "",
                    suggested_fix=item.get("suggestedFix") or item.get("replacementCode") or "",
                    agent=self.name
                ))
            
            return comments
            
        except Exception as e:
            logger.error(f"Critical failure parsing {self.name} response: {str(e)}")
            logger.debug(f"Full problematic content: {content[:1000]}...")
            return []
