"""ZIP file handler for extracting and processing ZIP archives."""
import zipfile
import tempfile
import shutil
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ZipHandler:
    """Handle ZIP file extraction and validation."""
    
    def __init__(self, max_size: int = 1024 * 1024 * 1024):  # 1GB default
        """
        Initialize ZIP handler.
        
        Args:
            max_size: Maximum total extracted size in bytes
        """
        self.max_size = max_size
        self.temp_dir = None
    
    async def extract(self, zip_path: str) -> str:
        """
        Extract ZIP file to temporary directory.
        
        Args:
            zip_path: Path to ZIP file
            
        Returns:
            Path to extracted directory
            
        Raises:
            ValueError: If ZIP is invalid or too large
        """
        try:
            # Validate ZIP file
            if not zipfile.is_zipfile(zip_path):
                raise ValueError("Invalid ZIP file")
            
            # Create temp directory
            self.temp_dir = tempfile.mkdtemp(prefix='code_review_')
            logger.info(f"Extracting to {self.temp_dir}")
            
            # Extract with size validation
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Check total size
                total_size = sum(info.file_size for info in zip_ref.infolist())
                if total_size > self.max_size:
                    raise ValueError(
                        f"ZIP file too large: {total_size / 1024 / 1024:.2f}MB "
                        f"(max: {self.max_size / 1024 / 1024:.2f}MB)"
                    )

                # Validate paths to prevent zip-slip
                base_path = Path(self.temp_dir).resolve()
                for info in zip_ref.infolist():
                    extracted_path = (base_path / info.filename).resolve()
                    try:
                        extracted_path.relative_to(base_path)
                    except ValueError:
                        raise ValueError(f"Unsafe path in ZIP: {info.filename}")

                # Extract all files (safe after validation)
                zip_ref.extractall(self.temp_dir)
                logger.info(f"Extracted {len(zip_ref.namelist())} files")
            
            return self.temp_dir
        
        except zipfile.BadZipFile:
            self.cleanup()
            raise ValueError("Corrupted ZIP file")
        except Exception as e:
            self.cleanup()
            raise ValueError(f"Failed to extract ZIP: {str(e)}")
    
    def cleanup(self):
        """Remove temporary directory."""
        if self.temp_dir and Path(self.temp_dir).exists():
            try:
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up {self.temp_dir}")
            except Exception as e:
                logger.error(f"Failed to cleanup {self.temp_dir}: {e}")
