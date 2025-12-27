"""
Base downloader class for all dataset downloaders.
"""
import os
import zipfile
import requests
from abc import ABC, abstractmethod
from typing import List, Optional
from tqdm import tqdm
import config
from src.utils.logger import setup_logger

class BaseDownloader(ABC):
    """Abstract base class for dataset downloaders."""
    
    def __init__(self, dataset_key: str):
        """
        Initialize downloader.
        
        Args:
            dataset_key: Key from config.DATASETS
        """
        self.dataset_key = dataset_key
        self.config = config.DATASETS[dataset_key]
        self.logger = setup_logger(f"Downloader.{self.config['name']}", config.LOGS_DIR)
        self.local_path = self.config['local_path']
        
    def ensure_directory(self) -> None:
        """Create local directory if it doesn't exist."""
        os.makedirs(self.local_path, exist_ok=True)
    
    def download_file(self, url: str, output_path: str, chunk_size: int = 8192) -> bool:
        """
        Download a file with progress bar.
        
        Args:
            url: URL to download from
            output_path: Path to save file
            chunk_size: Chunk size for streaming
            
        Returns:
            True if successful, False otherwise
        """
        try:
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'wb') as f, tqdm(
                desc=f"Downloading {os.path.basename(output_path)}",
                total=total_size,
                unit='B',
                unit_scale=True,
                unit_divisor=1024
            ) as pbar:
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        pbar.update(len(chunk))
            
            self.logger.info(f"Downloaded: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to download {url}: {str(e)}")
            return False
    
    def extract_zip(self, zip_path: str, extract_to: Optional[str] = None) -> bool:
        """
        Extract ZIP file.
        
        Args:
            zip_path: Path to ZIP file
            extract_to: Directory to extract to (default: same as ZIP location)
            
        Returns:
            True if successful, False otherwise
        """
        if extract_to is None:
            extract_to = os.path.dirname(zip_path)
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
            self.logger.info(f"Extracted {zip_path} to {extract_to}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to extract {zip_path}: {str(e)}")
            return False
    
    def is_downloaded(self) -> bool:
        """
        Check if dataset is already downloaded.
        
        Returns:
            True if dataset appears to be downloaded
        """
        if not os.path.exists(self.local_path):
            return False
        
        # Check if directory has files
        files = [f for f in os.listdir(self.local_path) if os.path.isfile(os.path.join(self.local_path, f))]
        return len(files) > 0
    
    @abstractmethod
    def download(self) -> bool:
        """
        Download the dataset.
        
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    def get_audio_files(self) -> List[str]:
        """
        Get list of all audio files in the downloaded dataset.
        
        Returns:
            List of audio file paths
        """
        pass

