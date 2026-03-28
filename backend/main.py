from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import json
from typing import List, Optional
import logging
from datetime import datetime
import tempfile
import os
from pathlib import Path
import asyncio

# Import services
from services.file_scanner import FileScanner, CODE_EXTENSIONS, SPECIAL_FILENAMES
from services.tree_builder import TreeBuilder
from services.zip_handler import ZipHandler
from services.github_handler import GitHubHandler
from services.project_analyzer import ProjectAnalyzer
from services.export_service import ExportService
from services.severity import normalize_severity
from services.job_store import job_store
from services.db import init_db
from services.history_store import history_store

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Code Review AI API", version="1.0.0")

@app.on_event("startup")
async def on_startup():
    await init_db()

# CORS middleware to allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Add logging middleware
@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"Incoming request: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"Response status: {response.status_code}")
    return response


# Pydantic models
class CodeAnalysisRequest(BaseModel):
    code: str
    filename: str
    language: str = "python"

class CodeComment(BaseModel):
    id: str
    lineStart: int
    lineEnd: int
    severity: str  # critical, major, minor, trivial
    title: str
    description: str
    originalCode: str = ""
    replacementCode: str = ""
    suggestion: str = ""
    category: str = "general"  # security, performance, style, i18n, best_practices
    agent: str = ""  # Name of the agent that produced this comment

class AnalysisResponse(BaseModel):
    comments: List[CodeComment]
    summary: str
    filename: str

class GitHubRepoRequest(BaseModel):
    repo_url: str
    branch: Optional[str] = None
    mode: Optional[str] = "deep"
    model: Optional[str] = None
    max_files: Optional[int] = None
    agent_keys: Optional[List[str]] = None
    max_concurrent: Optional[int] = None

class MultiAgentRequest(CodeAnalysisRequest):
    mode: Optional[str] = "deep"  # "fast" | "deep"
    model: Optional[str] = None
    agent_keys: Optional[List[str]] = None
    num_predict: Optional[int] = None

class ProjectAnalysisResponse(BaseModel):
    project_name: str
    project_tree: Optional[str] = None
    total_files: int
    file_reviews: List[dict]
    critical_issues: List[dict]
    major_issues: List[dict]
    minor_issues: List[dict]
    trivial_issues: List[dict] = []
    total_issues: int
    project_summary: str
    category_counts: Optional[dict] = None
    repo_info: Optional[dict] = None

class HistoryRequest(BaseModel):
    id: Optional[str] = None
    type: str
    title: str
    createdAt: Optional[str] = None
    data: dict
    originalCode: Optional[str] = None


# Ollama configuration
OLLAMA_BASE_URL = "http://localhost:11434"

async def _fetch_models() -> list:
    async with httpx.AsyncClient(timeout=30.0) as client:
        logger.info("Connecting to Ollama...")
        response = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
        response.raise_for_status()
        data = response.json()
        return data.get("models", [])

async def get_available_model(preferred: Optional[str] = None, mode: str = "deep") -> str:
    """Select the best available Ollama model for code review."""
    try:
        models = await _fetch_models()
        logger.info(f"Found {len(models)} models: {[m['name'] for m in models]}")

        if preferred:
            for model in models:
                if preferred.lower() == model["name"].lower():
                    logger.info(f"Using requested model: {model['name']}")
                    return model["name"]

        if mode == "fast":
            # Pick smallest model for speed
            models_sorted = sorted(models, key=lambda m: m.get("size", 0))
            if models_sorted:
                logger.info(f"Using fast model: {models_sorted[0]['name']}")
                return models_sorted[0]["name"]

        # Preferred models for code review
        preferred_models = [
            "deepseek-coder:6.7b",
            "deepseek-coder",
            "codellama",
            "llama3.2",
            "llama3.1",
            "llama3",
            "llama2",
            "mistral",
            "qwen",
            "gemma",
        ]

        # Find the first preferred model
        for preferred_name in preferred_models:
            for model in models:
                if preferred_name.lower() in model["name"].lower():
                    logger.info(f"Using model: {model['name']}")
                    return model["name"]

        # Fallback to first available model
        if models:
            logger.info(f"Using fallback model: {models[0]['name']}")
            return models[0]["name"]

        raise HTTPException(status_code=500, detail="No Ollama models available")
    except httpx.TimeoutException as e:
        logger.error(f"Timeout connecting to Ollama: {e}")
        raise HTTPException(
            status_code=503,
            detail="Timeout connecting to Ollama. Make sure it's running on localhost:11434"
        )
    except httpx.RequestError as e:
        logger.error(f"Request error connecting to Ollama: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Cannot connect to Ollama: {str(e)}"
        )

def build_code_review_prompt(code: str, filename: str, language: str) -> str:
    """Build the prompt for Ollama to perform code review."""
    return f"""You are an expert Senior Software Engineer and Code Auditor with strong experience in system design, security, performance, and best practices.

Your task is to review the uploaded code file: "{filename}" (Language: {language})

Analyze the code step-by-step and provide a professional, structured code review.

INSTRUCTIONS:

1. Read the code carefully and understand its purpose
2. Identify all issues, bugs, vulnerabilities, and improvement opportunities
3. Classify each issue by severity:
   - critical: Security risks, crashes, data loss, SQL injection, XSS, authentication bypass
   - major: Performance issues, logic errors, bad design, memory leaks, race conditions
   - minor: Code quality, readability, maintainability, missing documentation
   - trivial: Micro-issues or low-risk polish suggestions

4. For EVERY issue you find, provide:
   - Exact line numbers (lineStart, lineEnd)
   - Clear title (short description)
   - Detailed explanation of why it's a problem
   - Impact on the system
   - Concrete code suggestion to fix it
   - originalCode should be the exact lines from the file when possible

5. Focus on:
   - Security vulnerabilities (SQL injection, XSS, authentication issues, data exposure)
   - Performance issues (inefficient algorithms, N+1 queries, memory leaks)
   - Code quality (readability, maintainability, SOLID principles)
   - Potential bugs (edge cases, race conditions, null pointer issues)
   - Best practices for {language}

6. Provide a summary that includes:
   - Overall code quality assessment
   - Total issues found by severity
   - Main concerns
   - Recommended next steps

IMPORTANT: Your response MUST be valid JSON with this EXACT structure:

{{
  "summary": "Professional summary of code quality, main issues, and overall assessment. Include total counts by severity.",
  "comments": [
    {{
      "lineStart": <number>,
      "lineEnd": <number>,
      "severity": "critical|major|minor|trivial",
      "title": "Short, clear issue title",
      "description": "Detailed explanation: What is the problem? Why is it a problem? What is the impact?",
      "originalCode": "The exact snippet of code from original file that has the issue",
      "replacementCode": "Complete, working code snippet that replaces the originalCode and fixes the issue"
    }}
  ]
}}

CODE TO REVIEW:
```{language}
{code}
```

Respond ONLY with the JSON object. No markdown, no extra text, just pure JSON."""

def _extract_original_code(code: str, line_start: int, line_end: int) -> str:
    """Extract original code lines for diff display."""
    if not code:
        return ""
    lines = code.splitlines()
    start = max(1, line_start) - 1
    end = max(line_start, line_end)
    end = min(len(lines), end)
    if start >= len(lines) or end <= start:
        return ""
    return "\n".join(lines[start:end])


def _detect_language_for_path(path: str) -> Optional[str]:
    name = Path(path).name
    ext = Path(path).suffix.lower()
    language_override = None
    if ext == '':
        special = SPECIAL_FILENAMES.get(name.lower())
        if special:
            ext = special['extension']
            language_override = special['language']
    if ext not in CODE_EXTENSIONS:
        return None
    lang_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.tsx': 'typescript',
        '.jsx': 'javascript',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.h': 'c',
        '.hpp': 'cpp',
        '.go': 'go',
        '.rs': 'rust',
        '.rb': 'ruby',
        '.php': 'php',
        '.cs': 'csharp',
        '.swift': 'swift',
        '.kt': 'kotlin',
        '.scala': 'scala',
        '.r': 'r',
        '.sql': 'sql',
        '.sh': 'bash',
        '.bash': 'bash',
        '.ps1': 'powershell',
        '.html': 'html',
        '.css': 'css',
        '.scss': 'scss',
        '.vue': 'vue',
        '.dart': 'dart',
        '.dockerfile': 'dockerfile',
        '.makefile': 'makefile',
        '.cmake': 'cmake',
    }
    return language_override or lang_map.get(ext, 'text')


def _build_tree_from_paths(paths: List[str], root_name: str, max_depth: int = 5, max_entries: int = 2000) -> str:
    tree = {}
    count = 0
    for path in paths:
        if count >= max_entries:
            break
        parts = [p for p in path.split('/') if p]
        node = tree
        for depth, part in enumerate(parts):
            if depth >= max_depth:
                break
            node = node.setdefault(part, {})
        count += 1

    lines = [f"{root_name}/"]

    def render(node, prefix=""):
        entries = sorted(node.keys())
        for i, name in enumerate(entries):
            is_last = i == len(entries) - 1
            connector = "└── " if is_last else "├── "
            lines.append(prefix + connector + name + ("/" if node[name] else ""))
            if node[name]:
                extension = "    " if is_last else "│   "
                render(node[name], prefix + extension)

    render(tree)
    if len(paths) > max_entries:
        lines.append(f"... ({len(paths) - max_entries} more entries)")
    return "\n".join(lines)

def _fill_missing_originals(comments: List[CodeComment], code: str) -> None:
    for c in comments:
        if not c.originalCode:
            snippet = _extract_original_code(code, c.lineStart, c.lineEnd)
            if snippet:
                c.originalCode = snippet

def parse_ai_response(ai_response: str, filename: str) -> AnalysisResponse:
    """Parse Ollama's response into structured data."""
    try:
        # Extract content between markdown code blocks if present
        if "```json" in ai_response:
            ai_response = ai_response.split("```json")[1].split("```")[0].strip()
        elif "```" in ai_response:
            ai_response = ai_response.split("```")[1].split("```")[0].strip()
            
        # Try to extract JSON object
        json_start = ai_response.find('{')
        json_end = ai_response.rfind('}') + 1
        
        if json_start == -1 or json_end == 0:
            raise ValueError("No JSON object found in response")
        
        json_str = ai_response[json_start:json_end]
        parsed = json.loads(json_str)
        
        # Build response
        comments = []
        for idx, comment in enumerate(parsed.get("comments", [])):
            comments.append(CodeComment(
                id=f"comment-{idx}",
                lineStart=comment.get("lineStart", 1),
                lineEnd=comment.get("lineEnd", 1),
                severity=normalize_severity(comment.get("severity"), "minor"),
                title=comment.get("title", "Code Review Comment"),
                description=comment.get("description", ""),
                originalCode=comment.get("originalCode", ""),
                replacementCode=comment.get("replacementCode", ""),
                suggestion=comment.get("replacementCode", comment.get("suggestion", "")),
            ))
        
        # Extract summary (handling case where AI returns dict instead of string)
        raw_summary = parsed.get("summary", "Code analysis completed.")
        if isinstance(raw_summary, dict):
            # Convert dict to readable string
            raw_summary = json.dumps(raw_summary, indent=2)
        summary_str = str(raw_summary)
        
        return AnalysisResponse(
            comments=comments,
            summary=summary_str,
            filename=filename
        )
    except (json.JSONDecodeError, ValueError) as e:
        logger.error(f"Failed to parse AI response: {e}")
        # Save raw response to a debug file
        debug_path = f"debug_response_{int(datetime.now().timestamp())}.txt"
        with open(debug_path, "w", encoding="utf-8") as f:
            f.write(ai_response)
        logger.error(f"Full raw response saved to: {debug_path}")
        logger.error(f"Raw response (first 1000 chars): {ai_response[:1000]}")
        
        # Fallback response
        return AnalysisResponse(
            comments=[
                CodeComment(
                    id="fallback-1",
                    lineStart=1,
                    lineEnd=5,
                    severity="minor",
                    title="AI Response Parsing Error",
                    description="The AI model returned an unexpected format. Check server logs for details.",
                    suggestion="// Unable to generate suggestion"
                )
            ],
            summary="Analysis completed but response format was unexpected.",
            filename=filename
        )

@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_code(request: CodeAnalysisRequest):
    """Analyze code using Ollama."""
    try:
        logger.info(f"Analyzing {request.filename} ({request.language})...")
        
        # Get available model
        model_name = await get_available_model()
        logger.info(f"Selected model: {model_name}")
        
        # Build prompt
        prompt = build_code_review_prompt(request.code, request.filename, request.language)
        
        # Call Ollama
        logger.info("Sending request to Ollama...")
        timeout = httpx.Timeout(30.0, read=900.0)  # 30s connect, 15min read
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "top_p": 0.9,
                        "num_predict": 2000,
                    }
                }
            )
            response.raise_for_status()
            data = response.json()
            ai_response = data.get("response", "")
            
            if not ai_response:
                raise HTTPException(status_code=500, detail="Empty response from Ollama")
            
            logger.info("Received response from Ollama")
        
        # Parse response
        analysis = parse_ai_response(ai_response, request.filename)
        _fill_missing_originals(analysis.comments, request.code)
        logger.info(f"Analysis complete: {len(analysis.comments)} comments found")
        
        return analysis
    except httpx.TimeoutException as e:
        logger.error(f"Ollama timeout error: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=503,
            detail="Request to Ollama timed out. The model may be processing a large file. Try again with a smaller file."
        )
    except httpx.RequestError as e:
        logger.error(f"Ollama request error: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Failed to connect to Ollama: {type(e).__name__}. Make sure it's running."
        )
    except Exception as e:
        logger.error(f"Analysis error: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze/file")
async def analyze_file(file: UploadFile = File(...)):
    """Analyze uploaded file."""
    try:
        # Read file content
        content = await file.read()
        code = content.decode('utf-8')
        
        # Determine language from extension
        ext = file.filename.split('.')[-1].lower()
        language_map = {
            'py': 'python',
            'js': 'javascript',
            'ts': 'typescript',
            'tsx': 'typescript',
            'jsx': 'javascript',
            'java': 'java',
            'cpp': 'cpp',
            'c': 'c',
            'go': 'go',
            'rs': 'rust',
            'rb': 'ruby',
            'php': 'php',
            'dockerfile': 'dockerfile',
            'makefile': 'makefile',
            'cmakelists': 'cmake',
        }
        language = language_map.get(ext, 'text')
        
        # Create request
        request = CodeAnalysisRequest(
            code=code,
            filename=file.filename,
            language=language
        )
        
        return await analyze_code(request)
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be a text file")
    except Exception as e:
        logger.error(f"File upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Multi-agent orchestrator (lazy initialization)
_orchestrator = None

def get_orchestrator(model_name: str, num_predict: int = 2000):
    """Get or create the multi-agent orchestrator."""
    global _orchestrator
    if (
        _orchestrator is None
        or _orchestrator.model_name != model_name
        or _orchestrator.num_predict != num_predict
    ):
        from agents.orchestrator import CodeReviewOrchestrator
        _orchestrator = CodeReviewOrchestrator(
            model_name=model_name,
            base_url=OLLAMA_BASE_URL,
            num_predict=num_predict
        )
    return _orchestrator

async def _run_job(job_id: str, coro):
    await job_store.update(job_id, status="running", progress=0, message="Running")
    try:
        result = await coro
        await job_store.update(job_id, status="completed", progress=100, message="Completed", result=result)
    except Exception as e:
        await job_store.update(job_id, status="failed", error=str(e), message="Failed")


async def _analyze_multi_agent(request: MultiAgentRequest) -> AnalysisResponse:
    logger.info(f"Multi-agent analysis of {request.filename} ({request.language})...")
    mode = (request.mode or "deep").lower()
    model_name = await get_available_model(preferred=request.model, mode=mode)
    logger.info(f"Selected model for multi-agent: {model_name} (mode={mode})")
    num_predict = request.num_predict or (800 if mode == "fast" else 2000)
    orchestrator = get_orchestrator(model_name, num_predict=num_predict)
    agent_keys = request.agent_keys
    if not agent_keys and mode == "fast":
        agent_keys = ["correctness", "security", "performance"]

    result = await orchestrator.review_parallel(
        code=request.code,
        filename=request.filename,
        language=request.language,
        agent_keys=agent_keys
    )

    comments = []
    for idx, c in enumerate(result.get("comments", [])):
        comments.append(CodeComment(
            id=f"agent-{idx}",
            lineStart=c.get("line_start", 1),
            lineEnd=c.get("line_end", 1),
            severity=normalize_severity(c.get("severity"), "minor"),
            title=c.get("title", "Code Issue"),
            description=c.get("description", ""),
            originalCode=c.get("original_code")
            or _extract_original_code(request.code, c.get("line_start", 1), c.get("line_end", 1)),
            replacementCode=c.get("suggested_fix", ""),
            suggestion=c.get("suggested_fix", ""),
            category=c.get("category", "general"),
            agent=c.get("agent", "")
        ))

    logger.info(f"Multi-agent analysis complete: {len(comments)} comments from {len(set(c.agent for c in comments))} agents")

    return AnalysisResponse(
        comments=comments,
        summary=result.get("summary", "Analysis complete."),
        filename=request.filename
    )

@app.post("/api/analyze/multi-agent", response_model=AnalysisResponse)
async def analyze_code_multi_agent(request: MultiAgentRequest):
    """
    Analyze code using multi-agent system (PrimeMover-style).
    Uses specialist agents for security, performance, style, i18n, best practices, correctness.
    """
    try:
        return await _analyze_multi_agent(request)
    except Exception as e:
        logger.error(f"Multi-agent analysis error: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze/multi-agent/async")
async def analyze_code_multi_agent_async(request: MultiAgentRequest):
    job = await job_store.create("file", meta={"filename": request.filename})

    async def runner():
        return await _analyze_multi_agent(request)

    asyncio.create_task(_run_job(job["id"], runner()))
    return {"job_id": job["id"]}

async def _analyze_project_zip_bytes(
    filename: str,
    content: bytes,
    mode: str,
    model: Optional[str],
    max_files: Optional[int],
    max_concurrent: Optional[int],
    progress_callback=None
):
    zip_handler = None
    tmp_path = None
    try:
        logger.info(f"Received project ZIP: {filename}")
        mode = (mode or "deep").lower()

        with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        zip_handler = ZipHandler(max_size=1024 * 1024 * 1024)  # 1GB
        extracted_dir = await zip_handler.extract(tmp_path)

        tree_builder = TreeBuilder(extracted_dir)
        project_tree = tree_builder.build()

        scanner = FileScanner(extracted_dir, max_file_size=10 * 1024 * 1024)
        files = scanner.scan()
        logger.info(f"Found {len(files)} files to analyze")

        effective_max_files = max_files or (30 if mode == "fast" else 100)
        file_contents = []
        for file_info in files[:effective_max_files]:
            try:
                with open(file_info.path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    file_contents.append({
                        'path': file_info.relative_path,
                        'content': content,
                        'language': file_info.language
                    })
            except Exception as e:
                logger.error(f"Failed to read {file_info.path}: {e}")

        model_name = await get_available_model(preferred=model, mode=mode)
        num_predict = 800 if mode == "fast" else 2000
        analyzer = ProjectAnalyzer(model_name=model_name, num_predict=num_predict)
        effective_max_concurrent = max_concurrent or (3 if mode == "fast" else 2)
        results = await analyzer.analyze_project(
            files=file_contents,
            project_name=Path(filename).stem,
            max_files=effective_max_files,
            max_concurrent=effective_max_concurrent,
            agent_keys=["correctness", "security", "performance"] if mode == "fast" else None,
            progress_callback=progress_callback
        )

        results['project_tree'] = project_tree
        return results
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception as e:
                logger.warning(f"Failed to remove temp zip {tmp_path}: {e}")
        if zip_handler:
            zip_handler.cleanup()


@app.post("/api/analyze/project", response_model=ProjectAnalysisResponse)
async def analyze_project_zip(
    file: UploadFile = File(...),
    mode: str = Form("deep"),
    model: Optional[str] = Form(None),
    max_files: Optional[int] = Form(None),
    max_concurrent: Optional[int] = Form(None)
):
    """Analyze entire project from ZIP file."""
    try:
        content = await file.read()
        return await _analyze_project_zip_bytes(file.filename, content, mode, model, max_files, max_concurrent)
    except Exception as e:
        logger.error(f"Project analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/project/async")
async def analyze_project_zip_async(
    file: UploadFile = File(...),
    mode: str = Form("deep"),
    model: Optional[str] = Form(None),
    max_files: Optional[int] = Form(None),
    max_concurrent: Optional[int] = Form(None)
):
    job = await job_store.create("project", meta={"filename": file.filename})
    content = await file.read()

    async def progress_cb(done: int, total: int, current: str):
        pct = int((done / max(1, total)) * 100)
        await job_store.update(job["id"], progress=pct, message=f"{done}/{total} {current}")

    async def runner():
        return await _analyze_project_zip_bytes(file.filename, content, mode, model, max_files, max_concurrent, progress_callback=progress_cb)

    asyncio.create_task(_run_job(job["id"], runner()))
    return {"job_id": job["id"]}


@app.post("/api/analyze/project/folder/async")
async def analyze_project_folder_async(request: Request):
    form = await request.form(max_files=20000, max_fields=40000)
    files = form.getlist("files")
    paths = form.getlist("paths")
    mode = (form.get("mode") or "deep").lower()
    model = form.get("model")
    max_files = form.get("max_files")
    max_concurrent = form.get("max_concurrent")

    def _to_int(value: Optional[str]) -> Optional[int]:
        if value is None:
            return None
        try:
            return int(value)
        except ValueError:
            return None

    max_files = _to_int(max_files)
    max_concurrent = _to_int(max_concurrent)

    job = await job_store.create("project", meta={"folder": True, "file_count": len(files)})

    # Normalize paths
    normalized_paths: List[str] = []
    for idx, f in enumerate(files):
        if paths and idx < len(paths):
            p = paths[idx]
        else:
            p = getattr(f, "filename", None)
        if not p:
            p = getattr(f, "filename", None) or f"file_{idx}"
        normalized_paths.append(p.replace("\\", "/"))

    # Determine project root name
    root_name = "uploaded_folder"
    if normalized_paths:
        first = normalized_paths[0].split("/")[0]
        if first:
            root_name = first

    # Build file entries in-request (UploadFile won't be available in background)
    effective_max_files = max_files or (30 if mode == "fast" else 100)
    file_entries = []
    for path, f in zip(normalized_paths, files):
        if len(file_entries) >= effective_max_files:
            break
        language = _detect_language_for_path(path)
        if not language:
            continue
        try:
            content_bytes = await f.read()
            content = content_bytes.decode("utf-8", errors="ignore")
            file_entries.append({
                "path": path,
                "content": content,
                "language": language
            })
        except Exception as e:
            logger.error(f"Failed to read uploaded file {path}: {e}")

    project_tree = _build_tree_from_paths(normalized_paths, root_name)

    async def progress_cb(done: int, total: int, current: str):
        pct = int((done / max(1, total)) * 100)
        await job_store.update(job["id"], progress=pct, message=f"{done}/{total} {current}")

    async def runner():
        model_name = await get_available_model(preferred=model, mode=mode)
        num_predict = 800 if mode == "fast" else 2000
        analyzer = ProjectAnalyzer(model_name=model_name, num_predict=num_predict)
        effective_max_concurrent = max_concurrent or (3 if mode == "fast" else 2)
        results = await analyzer.analyze_project(
            files=file_entries,
            project_name=root_name,
            max_files=effective_max_files,
            max_concurrent=effective_max_concurrent,
            agent_keys=["correctness", "security", "performance"] if mode == "fast" else None,
            progress_callback=progress_cb
        )
        results["project_tree"] = project_tree
        return results

    asyncio.create_task(_run_job(job["id"], runner()))
    return {"job_id": job["id"]}

async def _analyze_github_repo(request: GitHubRepoRequest, progress_callback=None):
    github_handler = None
    try:
        logger.info(f"Analyzing GitHub repo: {request.repo_url}")
        mode = (request.mode or "deep").lower()

        github_handler = GitHubHandler(max_size=1024 * 1024 * 1024)
        repo_dir, repo_info = await github_handler.clone(request.repo_url, request.branch)

        max_file_size = 10 * 1024 * 1024
        effective_max_files = request.max_files or (30 if mode == "fast" else 100)
        checkout_mode = repo_info.get("checkout_mode", "working_tree")

        if checkout_mode == "no_checkout":
            from git import Repo
            repo = Repo(repo_dir)
            try:
                raw_paths = repo.git.ls_tree("-r", "--name-only", "HEAD")
                paths = [p for p in raw_paths.splitlines() if p.strip()]
            except Exception as e:
                raise ValueError(f"Failed to list repository files: {e}")

            project_tree = _build_tree_from_paths(paths, repo_info.get("name", "repository"))

            file_contents = []
            for path in paths:
                if len(file_contents) >= effective_max_files:
                    break
                language = _detect_language_for_path(path)
                if not language:
                    continue
                try:
                    size = int(repo.git.cat_file("-s", f"HEAD:{path}").strip())
                    if size > max_file_size:
                        continue
                except Exception:
                    # If size lookup fails, continue and attempt to read content
                    pass
                try:
                    content = repo.git.show(f"HEAD:{path}")
                    file_contents.append({
                        'path': path,
                        'content': content,
                        'language': language
                    })
                except Exception as e:
                    logger.error(f"Failed to read {path} from git: {e}")
            logger.info(f"Selected {len(file_contents)} files via git ls-tree (no checkout)")
        else:
            tree_builder = TreeBuilder(repo_dir)
            project_tree = tree_builder.build()

            scanner = FileScanner(repo_dir, max_file_size=max_file_size)
            files = scanner.scan()
            logger.info(f"Found {len(files)} files to analyze")

            file_contents = []
            for file_info in files[:effective_max_files]:
                try:
                    with open(file_info.path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        file_contents.append({
                            'path': file_info.relative_path,
                            'content': content,
                            'language': file_info.language
                        })
                except Exception as e:
                    logger.error(f"Failed to read {file_info.path}: {e}")

        model_name = await get_available_model(preferred=request.model, mode=mode)
        num_predict = 800 if mode == "fast" else 2000
        analyzer = ProjectAnalyzer(model_name=model_name, num_predict=num_predict)
        effective_max_concurrent = request.max_concurrent or (3 if mode == "fast" else 2)
        agent_keys = request.agent_keys or (["correctness", "security", "performance"] if mode == "fast" else None)
        results = await analyzer.analyze_project(
            files=file_contents,
            project_name=repo_info['name'],
            max_files=effective_max_files,
            max_concurrent=effective_max_concurrent,
            agent_keys=agent_keys,
            progress_callback=progress_callback
        )

        results['project_tree'] = project_tree
        results['repo_info'] = repo_info

        return results
    finally:
        if github_handler:
            github_handler.cleanup()


@app.post("/api/analyze/github", response_model=ProjectAnalysisResponse)
async def analyze_github_repo(request: GitHubRepoRequest):
    """Analyze GitHub repository."""
    try:
        return await _analyze_github_repo(request)
    except Exception as e:
        logger.error(f"GitHub analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/github/async")
async def analyze_github_repo_async(request: GitHubRepoRequest):
    job = await job_store.create("project", meta={"repo_url": request.repo_url})

    async def progress_cb(done: int, total: int, current: str):
        pct = int((done / max(1, total)) * 100)
        await job_store.update(job["id"], progress=pct, message=f"{done}/{total} {current}")

    async def runner():
        return await _analyze_github_repo(request, progress_callback=progress_cb)

    asyncio.create_task(_run_job(job["id"], runner()))
    return {"job_id": job["id"]}

@app.post("/api/export/{format}")
async def export_report(format: str, data: dict):
    """Export analysis report in various formats."""
    try:
        logger.info(f"Exporting report in {format} format. Data size: {len(str(data))} chars")
        if format == "json":
            return {"content": ExportService.to_json(data), "filename": "report.json"}
        elif format == "markdown":
            return {"content": ExportService.to_markdown(data), "filename": "report.md"}
        elif format == "pdf":
            # Generate PDF bytes in-memory to avoid Windows file locks
            pdf_content = ExportService.to_pdf_bytes(data)

            from fastapi.responses import Response
            return Response(
                content=pdf_content,
                media_type="application/pdf",
                headers={"Content-Disposition": "attachment; filename=report.pdf"}
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")
    except Exception as e:
        import traceback
        logger.error(f"Export error: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            response.raise_for_status()
            return {"status": "healthy", "ollama": "connected"}
    except:
        return {"status": "degraded", "ollama": "disconnected"}

@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@app.get("/api/models")
async def list_models():
    """List available Ollama models."""
    models = await _fetch_models()
    return {"models": models}

@app.get("/api/history")
async def list_history(limit: int = 50):
    items = await history_store.list(limit=limit)
    return {"items": items}

@app.post("/api/history")
async def save_history(request: HistoryRequest):
    record = await history_store.save(
        entry_type=request.type,
        title=request.title,
        data=request.data,
        original_code=request.originalCode,
        entry_id=request.id,
        created_at=request.createdAt,
    )
    return record

@app.delete("/api/history")
async def clear_history():
    await history_store.clear()
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
