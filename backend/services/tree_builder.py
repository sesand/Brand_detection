"""Directory tree builder for visualizing project structure."""
from pathlib import Path
from typing import List, Set
import logging

logger = logging.getLogger(__name__)

SKIP_DIRS = {
    'node_modules', '.git', '.svn', '.hg', '__pycache__', '.pytest_cache',
    'venv', 'env', '.env', 'virtualenv', '.venv', 'dist', 'build',
    '.next', '.nuxt', 'out', 'target', 'bin', 'obj',
}


class TreeBuilder:
    """Build ASCII directory tree."""
    
    def __init__(self, root_path: str, max_depth: int = 5):
        """
        Initialize tree builder.
        
        Args:
            root_path: Root directory
            max_depth: Maximum depth to display
        """
        self.root_path = Path(root_path)
        self.max_depth = max_depth
    
    def build(self) -> str:
        """
        Build ASCII tree representation.
        
        Returns:
            ASCII tree string
        """
        lines = [self.root_path.name + '/']
        self._build_tree(self.root_path, '', lines, 0)
        return '\n'.join(lines)
    
    def _build_tree(self, directory: Path, prefix: str, lines: List[str], depth: int):
        """Recursively build tree."""
        if depth >= self.max_depth:
            return
        
        try:
            # Get all items, sorted (dirs first, then files)
            items = sorted(directory.iterdir(), key=lambda x: (not x.is_dir(), x.name))
            
            # Filter out hidden and excluded items
            items = [
                item for item in items
                if not item.name.startswith('.') and item.name not in SKIP_DIRS
            ]
            
            for i, item in enumerate(items):
                is_last = i == len(items) - 1
                
                # Determine connector
                connector = '└── ' if is_last else '├── '
                
                # Add item to tree
                if item.is_dir():
                    lines.append(f"{prefix}{connector}{item.name}/")
                    # Recurse into directory
                    extension = '    ' if is_last else '│   '
                    self._build_tree(item, prefix + extension, lines, depth + 1)
                else:
                    lines.append(f"{prefix}{connector}{item.name}")
        
        except PermissionError:
            logger.warning(f"Permission denied: {directory}")
        except Exception as e:
            logger.error(f"Error building tree for {directory}: {e}")
    
    def build_json(self) -> dict:
        """
        Build JSON tree representation.
        
        Returns:
            Nested dictionary representing tree
        """
        return self._build_json_tree(self.root_path, 0)
    
    def _build_json_tree(self, directory: Path, depth: int) -> dict:
        """Recursively build JSON tree."""
        if depth >= self.max_depth:
            return {'name': directory.name, 'type': 'directory', 'children': []}
        
        node = {
            'name': directory.name,
            'type': 'directory',
            'children': []
        }
        
        try:
            items = sorted(directory.iterdir(), key=lambda x: (not x.is_dir(), x.name))
            items = [
                item for item in items
                if not item.name.startswith('.') and item.name not in SKIP_DIRS
            ]
            
            for item in items:
                if item.is_dir():
                    node['children'].append(self._build_json_tree(item, depth + 1))
                else:
                    node['children'].append({
                        'name': item.name,
                        'type': 'file',
                        'size': item.stat().st_size
                    })
        except Exception as e:
            logger.error(f"Error building JSON tree for {directory}: {e}")
        
        return node
