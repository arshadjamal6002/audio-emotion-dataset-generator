"""
CREMA-D dataset downloader.
"""
import os
import shutil
from typing import List
from src.downloaders.base_downloader import BaseDownloader
from src.utils.file_utils import find_audio_files

class CREMADDownloader(BaseDownloader):
    """Downloader for CREMA-D dataset."""
    
    def download(self) -> bool:
        """Download CREMA-D dataset."""
        if self.is_downloaded():
            self.logger.info("CREMA-D dataset already downloaded. Skipping.")
            return True
        
        self.ensure_directory()
        
        # Download from GitHub
        url = self.config['urls'][0]
        zip_path = os.path.join(self.local_path, "crema_d.zip")
        
        self.logger.info("Downloading CREMA-D dataset...")
        if not self.download_file(url, zip_path):
            return False
        
        # Extract ZIP
        self.logger.info("Extracting CREMA-D dataset...")
        if not self.extract_zip(zip_path, self.local_path):
            return False
        
        # Move files from subdirectory if needed
        # GitHub ZIPs typically extract to a subdirectory
        subdirs = [d for d in os.listdir(self.local_path) 
                  if os.path.isdir(os.path.join(self.local_path, d)) and d.startswith('CREMA')]
        if subdirs:
            subdir = os.path.join(self.local_path, subdirs[0])
            # Look for AudioWAV directory
            audio_wav_path = os.path.join(subdir, 'AudioWAV')
            if os.path.exists(audio_wav_path):
                # Move AudioWAV contents to local_path
                for item in os.listdir(audio_wav_path):
                    src = os.path.join(audio_wav_path, item)
                    dst = os.path.join(self.local_path, item)
                    if os.path.isdir(src):
                        shutil.copytree(src, dst, dirs_exist_ok=True)
                    else:
                        shutil.copy2(src, dst)
        
        # Remove ZIP file
        try:
            os.remove(zip_path)
        except Exception:
            pass
        
        return True
    
    def get_audio_files(self) -> List[str]:
        """Get all audio files from CREMA-D dataset."""
        return find_audio_files(self.local_path)

