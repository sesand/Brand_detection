"""Suggest static analysis tools based on languages."""
from __future__ import annotations

from typing import Iterable, List, Set

_TOOLS_BY_LANGUAGE = {
    "python": ["Ruff", "Mypy", "Pytest"],
    "javascript": ["ESLint", "Prettier", "Jest"],
    "typescript": ["ESLint", "Prettier", "tsc"],
    "dockerfile": ["Hadolint", "Docker Scout"],
    "go": ["golangci-lint", "go test"],
    "rust": ["Clippy", "cargo test"],
    "java": ["SpotBugs", "Checkstyle"],
    "csharp": ["Roslyn analyzers", "dotnet test"],
    "cpp": ["clang-tidy", "clang-format"],
    "c": ["clang-tidy", "clang-format"],
    "ruby": ["RuboCop", "RSpec"],
    "php": ["PHPStan", "PHPUnit"],
    "sql": ["SQLFluff"],
    "bash": ["ShellCheck"],
    "powershell": ["PSScriptAnalyzer"],
}


def suggest_tools(languages: Iterable[str]) -> List[str]:
    """Return a sorted, de-duplicated list of tool suggestions."""
    tools: Set[str] = set()
    for lang in languages:
        key = (lang or "").strip().lower()
        for tool in _TOOLS_BY_LANGUAGE.get(key, []):
            tools.add(tool)
    return sorted(tools)
