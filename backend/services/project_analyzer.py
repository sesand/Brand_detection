"""Project analyzer for multi-file code review using multi-agent system."""
import asyncio
from typing import List, Dict
from pathlib import Path
import logging
import httpx

from services.severity import normalize_severity
from services.tool_suggestions import suggest_tools

logger = logging.getLogger(__name__)


def _extract_original_code(code: str, line_start: int, line_end: int) -> str:
    if not code:
        return ""
    lines = code.splitlines()
    start = max(1, line_start) - 1
    end = max(line_start, line_end)
    end = min(len(lines), end)
    if start >= len(lines) or end <= start:
        return ""
    return "\n".join(lines[start:end])


class ProjectAnalyzer:
    """Analyze entire projects with multiple files using LangGraph specialist agents."""
    
    def __init__(
        self,
        ollama_url: str = "http://localhost:11434",
        model_name: str = "deepseek-coder:6.7b",
        num_predict: int = 2000,
        timeout: float = 900.0
    ):
        """
        Initialize project analyzer.
        
        Args:
            ollama_url: Ollama API base URL
        """
        self.ollama_url = ollama_url
        self.model_name = model_name
        self.num_predict = num_predict
        self.timeout = timeout
    
    async def analyze_project(
        self,
        files: List[Dict],
        project_name: str,
        max_concurrent: int = 2,
        max_files: int = 100,
        agent_keys: List[str] | None = None,
        progress_callback=None
    ) -> Dict:
        """
        Analyze all files in a project using the multi-agent orchestrator.
        """
        if max_files and len(files) > max_files:
            files = files[:max_files]

        logger.info(f"Starting multi-agent project analysis: {project_name} ({len(files)} files)")
        
        from agents.orchestrator import CodeReviewOrchestrator
        orchestrator = CodeReviewOrchestrator(
            model_name=self.model_name,
            base_url=self.ollama_url,
            num_predict=self.num_predict,
            timeout=self.timeout
        )
        
        # Analyze files in batches
        semaphore = asyncio.Semaphore(max_concurrent)
        total_files = len(files)
        completed = 0
        counter_lock = asyncio.Lock()
        
        async def analyzed_with_semaphore(f):
            nonlocal completed
            async with semaphore:
                try:
                    # Use parallel agent execution for each file
                    result = await orchestrator.review_parallel(
                        code=f['content'],
                        filename=f['path'],
                        language=f['language'],
                        agent_keys=agent_keys
                    )
                    
                    # Convert to camelCase for frontend consistency and add file ref
                    mapped_comments = []
                    for c in result.get("comments", []):
                        mapped_comments.append({
                            "id": f"{Path(f['path']).stem}-{len(mapped_comments)}",
                            "lineStart": c.get("line_start"),
                            "lineEnd": c.get("line_end"),
                            "severity": normalize_severity(c.get("severity"), "minor"),
                            "category": c.get("category"),
                            "agent": c.get("agent"),
                            "title": c.get("title"),
                            "description": c.get("description"),
                            "originalCode": c.get("original_code")
                            or _extract_original_code(f.get("content", ""), c.get("line_start", 1), c.get("line_end", 1)),
                            "replacementCode": c.get("suggested_fix"),
                            "suggestion": c.get("suggested_fix"),
                            "file": f['path']
                        })
                    
                    # Small delay between files to let Ollama breathe
                    await asyncio.sleep(0.5)
                    
                    return {
                        'file': f['path'],
                        'comments': mapped_comments,
                        'summary': result.get("summary", ""),
                        'language': f.get('language', 'text'),
                        'error': False
                    }
                except Exception as e:
                    logger.error(f"Error analyzing {f['path']}: {e}")
                    return {
                        'file': f['path'],
                        'comments': [],
                        'summary': f"Analysis failed: {str(e)}",
                        'language': f.get('language', 'text'),
                        'error': True
                    }
                finally:
                    if progress_callback:
                        async with counter_lock:
                            completed += 1
                            try:
                                await progress_callback(completed, total_files, f['path'])
                            except Exception:
                                pass

        tasks = [analyzed_with_semaphore(file) for file in files]
        file_reviews = await asyncio.gather(*tasks, return_exceptions=False)
        
        return self._aggregate_results(file_reviews, project_name)
    
    def _aggregate_results(self, file_reviews: List[Dict], project_name: str) -> Dict:
        """Aggregate all file reviews into project summary with multi-agent support."""
        critical_issues = []
        major_issues = []
        minor_issues = []
        trivial_issues = []
        
        category_counts = {}
        
        for review in file_reviews:
            for comment in review.get('comments', []):
                # Ensure file reference is present for global issue lists
                if 'file' not in comment:
                    comment['file'] = review['file']
                
                severity = normalize_severity(comment.get('severity'), 'minor')
                category = comment.get('category', 'general')
                
                # Track category distribution
                category_counts[category] = category_counts.get(category, 0) + 1
                
                if severity == 'critical':
                    critical_issues.append(comment)
                elif severity == 'major':
                    major_issues.append(comment)
                elif severity == 'trivial':
                    trivial_issues.append(comment)
                else:
                    minor_issues.append(comment)
        
        # Generate project summary
        total_issues = len(critical_issues) + len(major_issues) + len(minor_issues) + len(trivial_issues)
        
        languages = {review.get("language", "") for review in file_reviews}
        tools = suggest_tools(languages)

        tools_section = ""
        if tools:
            tools_section = "\nTools to consider:\n" + "\n".join([f"- {t}" for t in tools])

        project_summary = f"""@primemoverai[bot] commented on this review.

Actionable comments posted: {total_issues}

Caution
All comments are outside diff range because this is a full-project scan. Inline references use line numbers.

Files analyzed: {len(file_reviews)}

Severity breakdown:
- 🔴 Critical: {len(critical_issues)}
- 🟠 Major: {len(major_issues)}
- 🟡 Minor: {len(minor_issues)}
- 🔵 Trivial: {len(trivial_issues)}

Key areas of concern:
{chr(10).join([f"- {cat.replace('_', ' ').capitalize()}: {count}" for cat, count in sorted(category_counts.items())])}

Overall status: {'⚠️ Critical attention required' if critical_issues else '✅ Healthy' if total_issues < 10 else 'ℹ️ Improvements suggested'}
{tools_section}
"""
        
        return {
            'project_name': project_name,
            'total_files': len(file_reviews),
            'file_reviews': file_reviews,
            'critical_issues': critical_issues,
            'major_issues': major_issues,
            'minor_issues': minor_issues,
            'trivial_issues': trivial_issues,
            'total_issues': total_issues,
            'project_summary': project_summary,
            'category_counts': category_counts
        }
