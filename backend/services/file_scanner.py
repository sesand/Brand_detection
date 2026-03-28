"""File scanner utility for recursive directory scanning."""
import os
from pathlib import Path
from typing import List, Dict, Set, Optional
import logging

logger = logging.getLogger(__name__)

# File extensions to analyze
CODE_EXTENSIONS = {
    '.py', '.js', '.ts', '.tsx', '.jsx', '.java', '.cpp', '.c', '.h', '.hpp',
    '.go', '.rs', '.rb', '.php', '.cs', '.swift', '.kt', '.scala', '.r',
    '.sql', '.sh', '.bash', '.ps1', '.html', '.css', '.scss', '.sass',
    '.vue', '.svelte', '.dart', '.lua', '.perl', '.pl', '.m', '.mm',
    '.dockerfile', '.makefile', '.cmake',
}

# Directories to skip
SKIP_DIRS = {
    'node_modules', '.git', '.svn', '.hg', '__pycache__', '.pytest_cache',
    'venv', 'env', '.env', 'virtualenv', '.venv', 'dist', 'build',
    '.next', '.nuxt', 'out', 'target', 'bin', 'obj', '.gradle',
    'vendor', 'packages', '.idea', '.vscode', '.vs', 'coverage',
    '.nyc_output', 'bower_components', 'jspm_packages',
}

# Files to skip
SKIP_FILES = {
    '.DS_Store', 'Thumbs.db', '.gitignore', '.dockerignore',
    'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml',
}

SPECIAL_FILENAMES = {
    'dockerfile': { 'extension': '.dockerfile', 'language': 'dockerfile' },
    'makefile': { 'extension': '.makefile', 'language': 'makefile' },
    'cmakelists.txt': { 'extension': '.cmake', 'language': 'cmake' },
}

class FileInfo:
    """Information about a scanned file."""
    def __init__(
        self,
        path: str,
        relative_path: str,
        size: int,
        extension: str,
        language_override: Optional[str] = None
    ):
        self.path = path
        self.relative_path = relative_path
        self.size = size
        self.extension = extension
        self.language = language_override or self._detect_language()
        self.file_type = self._detect_type()
    
    def _detect_language(self) -> str:
        """Detect programming language from extension."""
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
        return lang_map.get(self.extension, 'text')
    
    def _detect_type(self) -> str:
        """Detect file type category."""
        if self.extension in CODE_EXTENSIONS:
            return 'code'
        elif self.extension in {'.json', '.yaml', '.yml', '.toml', '.ini', '.env'}:
            return 'config'
        elif self.extension in {'.md', '.txt', '.rst', '.pdf', '.doc', '.docx'}:
            return 'documentation'
        else:
            return 'other'
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'path': self.relative_path,
            'size': self.size,
            'extension': self.extension,
            'language': self.language,
            'type': self.file_type,
        }


class FileScanner:
    """Recursively scan directories for code files."""
    
    def __init__(self, root_path: str, max_file_size: int = 10 * 1024 * 1024):
        """
        Initialize scanner.
        
        Args:
            root_path: Root directory to scan
            max_file_size: Maximum file size in bytes (default 10MB per file)
        """
        self.root_path = Path(root_path)
        self.max_file_size = max_file_size
        self.files: List[FileInfo] = []
        self.total_size = 0
        self.skipped_files = 0
    
    def scan(self) -> List[FileInfo]:
        """
        Scan directory recursively.
        
        Returns:
            List of FileInfo objects
        """
        logger.info(f"Starting scan of {self.root_path}")
        self._scan_directory(self.root_path)
        logger.info(f"Scan complete: {len(self.files)} files, {self.total_size / 1024 / 1024:.2f}MB total")
        return self.files
    
    def _scan_directory(self, directory: Path):
        """Recursively scan a directory."""
        try:
            for item in directory.iterdir():
                # Skip hidden files/dirs and excluded dirs
                if item.name.startswith('.') or item.name in SKIP_DIRS:
                    continue
                
                if item.is_dir():
                    self._scan_directory(item)
                elif item.is_file():
                    self._process_file(item)
        except PermissionError:
            logger.warning(f"Permission denied: {directory}")
        except Exception as e:
            logger.error(f"Error scanning {directory}: {e}")
    
    def _process_file(self, file_path: Path):
        """Process a single file."""
        # Skip excluded files
        if file_path.name in SKIP_FILES:
            return
        
        # Get file info
        try:
            size = file_path.stat().st_size
            extension = file_path.suffix.lower()
            language_override = None
            if extension == '':
                special = SPECIAL_FILENAMES.get(file_path.name.lower())
                if special:
                    extension = special['extension']
                    language_override = special['language']
            
            # Skip if too large
            if size > self.max_file_size:
                logger.warning(f"Skipping large file: {file_path} ({size / 1024 / 1024:.2f}MB)")
                self.skipped_files += 1
                return
            
            # Only process code files
            if extension not in CODE_EXTENSIONS:
                return
            
            # Create FileInfo
            relative_path = str(file_path.relative_to(self.root_path))
            file_info = FileInfo(
                path=str(file_path),
                relative_path=relative_path,
                size=size,
                extension=extension,
                language_override=language_override
            )
            
            self.files.append(file_info)
            self.total_size += size
            
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
    
    def get_summary(self) -> Dict:
        """Get scan summary."""
        languages = {}
        for file in self.files:
            lang = file.language
            languages[lang] = languages.get(lang, 0) + 1
        
        return {
            'total_files': len(self.files),
            'total_size_mb': round(self.total_size / 1024 / 1024, 2),
            'skipped_files': self.skipped_files,
            'languages': languages,
            'file_types': {
                'code': sum(1 for f in self.files if f.file_type == 'code'),
                'config': sum(1 for f in self.files if f.file_type == 'config'),
                'documentation': sum(1 for f in self.files if f.file_type == 'documentation'),
            }
        }
