"""GitHub repository handler for cloning and analyzing repositories."""
import tempfile
import shutil
from pathlib import Path
import logging
from git import Repo, GitCommandError

logger = logging.getLogger(__name__)


class GitHubHandler:
    """Handle GitHub repository cloning."""
    
    def __init__(self, max_size: int = 1024 * 1024 * 1024):  # 1GB default
        """
        Initialize GitHub handler.
        
        Args:
            max_size: Maximum repository size in bytes
        """
        self.max_size = max_size
        self.temp_dir = None
    
    async def clone(self, repo_url: str, branch: str = None) -> tuple[str, dict]:
        """
        Clone GitHub repository.
        
        Args:
            repo_url: GitHub repository URL
            branch: Branch name (optional, defaults to main/master)
            
        Returns:
            Tuple of (directory_path, repo_info)
            
        Raises:
            ValueError: If repository is invalid or too large
        """
        try:
            # Normalize URL
            if not repo_url.startswith('http'):
                # Convert github.com/user/repo to full URL
                if repo_url.startswith('github.com/'):
                    repo_url = f"https://{repo_url}"
                else:
                    repo_url = f"https://github.com/{repo_url}"
            
            # Handle URLs with /tree/branch or /blob/branch
            # e.g. https://github.com/user/repo/tree/master -> base: .../user/repo, branch: master
            if '/tree/' in repo_url:
                base_url, branch_info = repo_url.split('/tree/', 1)
                repo_url = base_url
                if not branch:
                    branch = branch_info.split('/')[0]
            elif '/blob/' in repo_url:
                base_url, branch_info = repo_url.split('/blob/', 1)
                repo_url = base_url
                if not branch:
                    branch = branch_info.split('/')[0]

            # Remove trailing slash
            repo_url = repo_url.rstrip('/')

            # Remove .git suffix if present
            if repo_url.endswith('.git'):
                repo_url = repo_url[:-4]
            
            # Create temp directory
            self.temp_dir = tempfile.mkdtemp(prefix='github_review_')
            logger.info(f"Cloning {repo_url} (branch: {branch or 'default'}) to {self.temp_dir}")
            
            # Clone repository
            try:
                clone_kwargs = {
                    "url": repo_url,
                    "to_path": self.temp_dir,
                    "depth": 1,
                }
                if branch:
                    clone_kwargs["branch"] = branch

                repo = Repo.clone_from(**clone_kwargs)
                checkout_mode = "working_tree"
            except GitCommandError as e:
                err = str(e).lower()
                stderr = str(getattr(e, "stderr", "") or "").lower()
                stdout = str(getattr(e, "stdout", "") or "").lower()
                err_text = " ".join([err, stderr, stdout])
                if "not found" in err_text:
                    raise ValueError(f"Repository not found: {repo_url}")
                if "authentication" in err_text:
                    raise ValueError("Repository is private or requires authentication")

                # Some repos contain paths invalid on Windows. Fallback to no-checkout clone.
                if (
                    "checkout failed" in err_text
                    or "unable to checkout working tree" in err_text
                    or "unable to create file" in err_text
                    or "no such file or directory" in err_text
                ):
                    self.cleanup()
                    self.temp_dir = tempfile.mkdtemp(prefix='github_review_')
                    clone_kwargs = {
                        "url": repo_url,
                        "to_path": self.temp_dir,
                        "depth": 1,
                        "no_checkout": True,
                    }
                    if branch:
                        clone_kwargs["branch"] = branch
                    try:
                        repo = Repo.clone_from(**clone_kwargs)
                        checkout_mode = "no_checkout"
                    except GitCommandError as e2:
                        raise ValueError(f"Failed to clone repository: {str(e2)}")
                else:
                    # Last-chance fallback: try no-checkout before failing
                    self.cleanup()
                    self.temp_dir = tempfile.mkdtemp(prefix='github_review_')
                    clone_kwargs = {
                        "url": repo_url,
                        "to_path": self.temp_dir,
                        "depth": 1,
                        "no_checkout": True,
                    }
                    if branch:
                        clone_kwargs["branch"] = branch
                    try:
                        repo = Repo.clone_from(**clone_kwargs)
                        checkout_mode = "no_checkout"
                    except GitCommandError:
                        raise ValueError(f"Failed to clone repository: {str(e)}")
            
            # Check size
            total_size = sum(
                f.stat().st_size
                for f in Path(self.temp_dir).rglob('*')
                if f.is_file()
            )
            
            if total_size > self.max_size:
                raise ValueError(
                    f"Repository too large: {total_size / 1024 / 1024:.2f}MB "
                    f"(max: {self.max_size / 1024 / 1024:.2f}MB)"
                )
            
            # Get repository info
            repo_info = self._get_repo_info(repo, repo_url)
            repo_info["checkout_mode"] = checkout_mode
            
            logger.info(f"Cloned successfully: {repo_info['name']}")
            return self.temp_dir, repo_info
        
        except Exception as e:
            self.cleanup()
            if isinstance(e, ValueError):
                raise
            raise ValueError(f"Failed to clone repository: {str(e)}")
    
    def _get_repo_info(self, repo: Repo, repo_url: str) -> dict:
        """Extract repository information."""
        try:
            # Parse repo name from URL
            parts = repo_url.rstrip('/').split('/')
            repo_name = parts[-1]
            owner = parts[-2] if len(parts) >= 2 else 'unknown'
            
            # Get branch info
            try:
                branch = repo.active_branch.name
            except:
                branch = 'main'
            
            # Get commit info
            try:
                latest_commit = repo.head.commit
                commit_sha = latest_commit.hexsha[:7]
                commit_message = latest_commit.message.strip()
            except:
                commit_sha = 'unknown'
                commit_message = 'N/A'
            
            return {
                'name': repo_name,
                'owner': owner,
                'url': repo_url,
                'branch': branch,
                'latest_commit': commit_sha,
                'commit_message': commit_message,
            }
        except Exception as e:
            logger.error(f"Error getting repo info: {e}")
            return {
                'name': 'unknown',
                'owner': 'unknown',
                'url': repo_url,
                'branch': 'main',
            }
    
    def cleanup(self):
        """Remove temporary directory."""
        if self.temp_dir and Path(self.temp_dir).exists():
            try:
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up {self.temp_dir}")
            except Exception as e:
                logger.error(f"Failed to cleanup {self.temp_dir}: {e}")
