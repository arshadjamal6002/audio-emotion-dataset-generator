"""
RAVDESS dataset downloader.
"""
import os
from typing import List
from src.downloaders.base_downloader import BaseDownloader
from src.utils.file_utils import find_audio_files

class RAVDESSDownloader(BaseDownloader):
    """Downloader for RAVDESS dataset."""
    
    def download(self) -> bool:
        """Download RAVDESS dataset."""
        if self.is_downloaded():
            self.logger.info("RAVDESS dataset already downloaded. Skipping.")
            return True
        
        self.ensure_directory()
        
        # Download both ZIP files
        success = True
        for i, url in enumerate(self.config['urls']):
            zip_filename = f"ravdess_part_{i+1}.zip"
            zip_path = os.path.join(self.local_path, zip_filename)
            
            self.logger.info(f"Downloading RAVDESS part {i+1}...")
            if not self.download_file(url, zip_path):
                success = False
                continue
            
            # Extract ZIP
            self.logger.info(f"Extracting RAVDESS part {i+1}...")
            if not self.extract_zip(zip_path, self.local_path):
                success = False
                continue
            
            # Remove ZIP file after extraction
            try:
                os.remove(zip_path)
            except Exception:
                pass
        
        return success
    
    def get_audio_files(self) -> List[str]:
        """Get all audio files from RAVDESS dataset."""
        return find_audio_files(self.local_path)

