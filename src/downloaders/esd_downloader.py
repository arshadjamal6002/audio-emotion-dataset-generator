"""
ESD (Emotional Speech Dataset) downloader.
Filters for English-only files.
"""
import os
from typing import List
from src.downloaders.base_downloader import BaseDownloader
from src.utils.file_utils import find_audio_files

class ESDDownloader(BaseDownloader):
    """Downloader for ESD dataset with English-only filtering."""
    
    def download(self) -> bool:
        """Download ESD dataset from GitHub."""
        if self.is_downloaded():
            self.logger.info("ESD dataset already downloaded. Skipping.")
            return True
        
        self.ensure_directory()
        
        # Download from GitHub
        url = self.config['urls'][0]
        zip_path = os.path.join(self.local_path, "esd.zip")
        
        self.logger.info("Downloading ESD dataset...")
        if not self.download_file(url, zip_path):
            return False
        
        # Extract ZIP
        self.logger.info("Extracting ESD dataset...")
        if not self.extract_zip(zip_path, self.local_path):
            return False
        
        # Remove ZIP file
        try:
            os.remove(zip_path)
        except Exception:
            pass
        
        return True
    
    def get_audio_files(self) -> List[str]:
        """
        Get all audio files from ESD dataset, filtered for English-only.
        
        Returns:
            List of audio file paths (English subset only)
        """
        all_files = find_audio_files(self.local_path)
        
        # Filter for English files
        # ESD structure: .../Language/Emotion/Speaker/.../file.wav
        english_files = []
        for file_path in all_files:
            path_parts = file_path.split(os.sep)
            # Look for 'English' in path
            if 'English' in path_parts or 'english' in path_parts:
                english_files.append(file_path)
            # Also check if path contains 'En' or 'EN' (common abbreviation)
            elif any('En' in part or 'EN' in part for part in path_parts):
                english_files.append(file_path)
        
        if not english_files:
            # If no English filter found, return all files (user may need to filter manually)
            self.logger.warning(
                "Could not automatically filter English files. "
                "Returning all files. Please verify manually."
            )
            return all_files
        
        self.logger.info(f"Filtered {len(english_files)} English files from {len(all_files)} total files")
        return english_files

