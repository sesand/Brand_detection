"""
LangGraph Orchestrator - Coordinates multi-agent code review workflow.
Runs specialist agents in parallel and aggregates their results.
"""
import asyncio
from typing import Dict, List, Any, TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
import logging

from agents.base_agent import CodeComment, AgentState
from agents.security_agent import SecurityAgent
from agents.performance_agent import PerformanceAgent
from agents.style_agent import StyleAgent
from agents.i18n_agent import I18nAgent
from agents.best_practices_agent import BestPracticesAgent
from agents.correctness_agent import CorrectnessAgent

from services.severity import SEVERITY_ORDER, normalize_severity
from services.tool_suggestions import suggest_tools

logger = logging.getLogger(__name__)


class ReviewState(TypedDict):
    """State for the code review graph."""
    code: str
    filename: str
    language: str
    comments: List[Dict[str, Any]]
    metadata: Dict[str, Any]


class CodeReviewOrchestrator:
    """
    Orchestrates multi-agent code review using LangGraph.
    Runs specialist agents in parallel for comprehensive analysis.
    """
    
    def __init__(
        self,
        model_name: str = "deepseek-coder:6.7b",
        base_url: str = "http://localhost:11434",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        self.model_name = model_name
        self.base_url = base_url
        self.num_predict = num_predict
        self.timeout = timeout
        
        # Initialize specialist agents
        self.agents = {
            "security": SecurityAgent(model_name, base_url, num_predict=num_predict, timeout=timeout),
            "performance": PerformanceAgent(model_name, base_url, num_predict=num_predict, timeout=timeout),
            "style": StyleAgent(model_name, base_url, num_predict=num_predict, timeout=timeout),
            "i18n": I18nAgent(model_name, base_url, num_predict=num_predict, timeout=timeout),
            "best_practices": BestPracticesAgent(model_name, base_url, num_predict=num_predict, timeout=timeout),
            "correctness": CorrectnessAgent(model_name, base_url, num_predict=num_predict, timeout=timeout),
        }
        
        # Build the review graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        
        # Define the graph
        workflow = StateGraph(ReviewState)
        
        # Add nodes for each agent
        workflow.add_node("security_review", self._security_node)
        workflow.add_node("performance_review", self._performance_node)
        workflow.add_node("style_review", self._style_node)
        workflow.add_node("i18n_review", self._i18n_node)
        workflow.add_node("best_practices_review", self._best_practices_node)
        workflow.add_node("correctness_review", self._correctness_node)
        workflow.add_node("aggregate", self._aggregate_node)
        
        # Set entry point - we'll fan out to all agents
        workflow.set_entry_point("security_review")
        
        # Define edges - all agents run and then aggregate
        # For simplicity, we'll run them sequentially but they can be parallelized
        workflow.add_edge("security_review", "performance_review")
        workflow.add_edge("performance_review", "style_review")
        workflow.add_edge("style_review", "i18n_review")
        workflow.add_edge("i18n_review", "best_practices_review")
        workflow.add_edge("best_practices_review", "correctness_review")
        workflow.add_edge("correctness_review", "aggregate")
        workflow.add_edge("aggregate", END)
        
        return workflow.compile()
    
    async def _run_agent(self, agent_key: str, state: ReviewState) -> List[Dict[str, Any]]:
        """Run a single agent and return comments."""
        agent = self.agents[agent_key]
        agent_state = AgentState(
            code=state["code"],
            filename=state["filename"],
            language=state["language"],
            comments=[],
            metadata=state.get("metadata", {})
        )
        
        try:
            comments = await agent.analyze(agent_state)
            return [c.model_dump() for c in comments]
        except Exception as e:
            logger.error(f"Agent {agent_key} failed: {e}")
            return []
    
    async def _security_node(self, state: ReviewState) -> ReviewState:
        """Security analysis node."""
        comments = await self._run_agent("security", state)
        state["comments"].extend(comments)
        return state
    
    async def _performance_node(self, state: ReviewState) -> ReviewState:
        """Performance analysis node."""
        comments = await self._run_agent("performance", state)
        state["comments"].extend(comments)
        return state
    
    async def _style_node(self, state: ReviewState) -> ReviewState:
        """Style analysis node."""
        comments = await self._run_agent("style", state)
        state["comments"].extend(comments)
        return state
    
    async def _i18n_node(self, state: ReviewState) -> ReviewState:
        """i18n analysis node."""
        comments = await self._run_agent("i18n", state)
        state["comments"].extend(comments)
        return state
    
    async def _best_practices_node(self, state: ReviewState) -> ReviewState:
        """Best practices analysis node."""
        comments = await self._run_agent("best_practices", state)
        state["comments"].extend(comments)
        return state

    async def _correctness_node(self, state: ReviewState) -> ReviewState:
        """Correctness analysis node."""
        comments = await self._run_agent("correctness", state)
        state["comments"].extend(comments)
        return state
    
    def _aggregate_node(self, state: ReviewState) -> ReviewState:
        """Aggregate and deduplicate comments."""
        comments = state["comments"]
        
        # Normalize and sort by severity (critical first, then major, minor, trivial)
        for comment in comments:
            comment["severity"] = normalize_severity(comment.get("severity"))
        comments.sort(key=lambda c: (SEVERITY_ORDER.get(c.get("severity", "minor"), 2), c.get("line_start", 0)))
        
        # Count by category
        category_counts = {}
        for comment in comments:
            cat = comment.get("category", "general")
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        state["metadata"]["category_counts"] = category_counts
        state["metadata"]["total_comments"] = len(comments)
        
        return state
    
    async def review(self, code: str, filename: str, language: str) -> Dict[str, Any]:
        """
        Run full multi-agent code review.
        
        Args:
            code: Source code to review
            filename: Name of the file
            language: Programming language
            
        Returns:
            Dict containing comments and metadata
        """
        initial_state: ReviewState = {
            "code": code,
            "filename": filename,
            "language": language,
            "comments": [],
            "metadata": {}
        }
        
        logger.info(f"Starting multi-agent review of {filename}...")
        
        # Run the graph
        final_state = await self.graph.ainvoke(initial_state)
        
        # Generate summary
        summary = self._generate_summary(final_state)
        
        return {
            "filename": filename,
            "comments": final_state["comments"],
            "summary": summary,
            "metadata": final_state["metadata"]
        }
    
    async def review_parallel(
        self,
        code: str,
        filename: str,
        language: str,
        agent_keys: List[str] | None = None
    ) -> Dict[str, Any]:
        """
        Run all agents in parallel for faster analysis.
        This bypasses the graph for maximum speed.
        """
        initial_state: ReviewState = {
            "code": code,
            "filename": filename,
            "language": language,
            "comments": [],
            "metadata": {}
        }
        
        logger.info(f"Starting parallel multi-agent review of {filename}...")
        
        # Run all agents in parallel
        keys = agent_keys or list(self.agents.keys())
        tasks = [self._run_agent(key, initial_state) for key in keys if key in self.agents]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect all comments
        all_comments = []
        for result in results:
            if isinstance(result, list):
                all_comments.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"Agent failed: {result}")
        
        initial_state["comments"] = all_comments
        
        # Aggregate
        final_state = self._aggregate_node(initial_state)
        
        # Generate summary
        summary = self._generate_summary(final_state)
        
        return {
            "filename": filename,
            "comments": final_state["comments"],
            "summary": summary,
            "metadata": final_state["metadata"]
        }
    
    def _generate_summary(self, state: ReviewState) -> str:
        """Generate a human-readable summary of the review."""
        comments = state["comments"]
        metadata = state.get("metadata", {})
        
        if not comments:
            return "No issues found. The code looks good!"
        
        # Count by severity
        severity_counts = {}
        for c in comments:
            sev = normalize_severity(c.get("severity"), "minor")
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
        
        # Build summary
        parts = []
        
        total = len(comments)
        parts.append(f"@primemoverai[bot] commented on this review.\n")
        parts.append(f"Actionable comments posted: {total}\n")
        parts.append("Caution")
        parts.append("All comments are outside diff range because this is a full-file scan. Inline references use line numbers.\n")
        
        if severity_counts.get("critical", 0) > 0:
            parts.append(f"🔴 **{severity_counts['critical']} Critical** issues require immediate attention")
        
        if severity_counts.get("major", 0) > 0:
            parts.append(f"🟠 **{severity_counts['major']} Major** issues should be addressed")
        
        if severity_counts.get("minor", 0) > 0:
            parts.append(f"🟡 **{severity_counts['minor']} Minor** issues for improvement")
        
        if severity_counts.get("trivial", 0) > 0:
            parts.append(f"🔵 **{severity_counts['trivial']} Trivial** items for consideration")
        
        # Category breakdown
        cat_counts = metadata.get("category_counts", {})
        if cat_counts:
            parts.append("\n**By Category:**")
            for cat, count in sorted(cat_counts.items()):
                emoji = {
                    "security": "🔒",
                    "performance": "⚡",
                    "style": "🎨",
                    "i18n": "🌐",
                    "best_practices": "📐"
                }.get(cat, "📋")
                parts.append(f"- {emoji} {cat.replace('_', ' ').title()}: {count}")

        tools = suggest_tools([state.get("language", "")])
        if tools:
            parts.append("\n**Tools to consider:**")
            for tool in tools:
                parts.append(f"- {tool}")
        
        return "\n".join(parts)
