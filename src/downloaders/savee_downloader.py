"""
SAVEE dataset downloader using Hugging Face datasets library.
Fully automated download without manual intervention.
"""
import os
import soundfile as sf
from typing import List
from src.downloaders.base_downloader import BaseDownloader
from src.utils.file_utils import find_audio_files

class SAVEEDownloader(BaseDownloader):
    """Downloader for SAVEE dataset from Hugging Face."""
    
    def download(self) -> bool:
        """
        Download SAVEE dataset from Hugging Face.
        Fully automated using datasets library.
        """
        if self.is_downloaded():
            self.logger.info("SAVEE dataset already downloaded. Skipping.")
            return True
        
        self.ensure_directory()
        
        try:
            from datasets import load_dataset
            
            # Try primary repository first, then fallback
            huggingface_repos = [
                self.config.get('huggingface_repo', 'Ejfrai/SAVEE'),
                'limjiayi/SAVEE',
                'hughlan1214/SER'  # Combined dataset as fallback
            ]
            
            dataset = None
            used_repo = None
            
            for repo in huggingface_repos:
                try:
                    self.logger.info(f"Attempting to download SAVEE from Hugging Face: {repo}")
                    dataset = load_dataset(repo, trust_remote_code=True)
                    used_repo = repo
                    self.logger.info(f"Successfully loaded dataset from {repo}")
                    break
                except Exception as e:
                    self.logger.warning(f"Failed to load {repo}: {str(e)}")
                    continue
            
            if dataset is None:
                self.logger.error("Failed to download SAVEE from all attempted repositories")
                return False
            
            # Handle different dataset structures
            if isinstance(dataset, dict):
                # Multiple splits (train, test, etc.)
                splits = list(dataset.keys())
                self.logger.info(f"Found splits: {splits}")
            else:
                # Single dataset
                splits = ['train']
                dataset = {'train': dataset}
            
            # If using combined dataset (hughlan1214/SER), filter for SAVEE
            if 'hughlan1214/SER' in used_repo:
                self.logger.info("Filtering SAVEE files from combined dataset...")
                # The combined dataset may have a 'dataset' column or similar
                # We'll filter by filename pattern or other metadata
            
            # Extract audio files from dataset
            total_files = 0
            for split_name, split_data in dataset.items():
                split_len = len(split_data) if hasattr(split_data, '__len__') else 'unknown'
                self.logger.info(f"Processing split: {split_name} ({split_len} examples)")
                
                # Use tqdm for progress if available
                try:
                    from tqdm import tqdm
                    split_data_iter = tqdm(split_data, desc=f"Downloading {split_name}")
                except ImportError:
                    split_data_iter = split_data
                
                for idx, example in enumerate(split_data_iter):
                    try:
                        # Check if this is a SAVEE file (for combined datasets)
                        if 'hughlan1214/SER' in used_repo:
                            # Filter by dataset name or filename pattern
                            dataset_name = example.get('dataset', '').lower()
                            file_path = example.get('path', example.get('file', ''))
                            if 'savee' not in dataset_name and 'savee' not in file_path.lower():
                                continue
                        
                        # Handle different dataset structures
                        if 'audio' in example:
                            audio_data = example['audio']
                            # Audio can be dict with 'array' and 'sampling_rate' or path
                            if isinstance(audio_data, dict):
                                if 'path' in audio_data:
                                    # Audio file path - copy it
                                    audio_path = audio_data['path']
                                    if os.path.exists(audio_path):
                                        filename = os.path.basename(audio_path)
                                        # Ensure it's a SAVEE file
                                        if not filename.lower().startswith(('a', 'd', 'f', 'h', 'n', 'sa', 'su')):
                                            continue
                                        dest_path = os.path.join(self.local_path, filename)
                                        if not os.path.exists(dest_path):
                                            import shutil
                                            shutil.copy2(audio_path, dest_path)
                                            total_files += 1
                                elif 'array' in audio_data:
                                    # Audio array - save it
                                    audio_array = audio_data['array']
                                    sr = audio_data.get('sampling_rate', 16000)
                                    # Get emotion from example if available
                                    emotion = example.get('emotion', example.get('label', 'unknown'))
                                    filename = f"savee_{emotion}_{idx:05d}.wav"
                                    dest_path = os.path.join(self.local_path, filename)
                                    sf.write(dest_path, audio_array, sr)
                                    total_files += 1
                            elif isinstance(audio_data, str):
                                # Audio file path as string
                                if os.path.exists(audio_data):
                                    filename = os.path.basename(audio_data)
                                    dest_path = os.path.join(self.local_path, filename)
                                    if not os.path.exists(dest_path):
                                        import shutil
                                        shutil.copy2(audio_data, dest_path)
                                        total_files += 1
                        elif 'path' in example:
                            # Direct file path
                            file_path = example['path']
                            if os.path.exists(file_path) and file_path.endswith(('.wav', '.mp3', '.flac')):
                                filename = os.path.basename(file_path)
                                # Ensure it's a SAVEE file (SAVEE files typically start with emotion codes)
                                if not any(filename.lower().startswith(prefix) for prefix in ['a', 'd', 'f', 'h', 'n', 'sa', 'su']):
                                    continue
                                dest_path = os.path.join(self.local_path, filename)
                                if not os.path.exists(dest_path):
                                    import shutil
                                    shutil.copy2(file_path, dest_path)
                                    total_files += 1
                        elif 'file' in example:
                            # File path in 'file' field
                            file_path = example['file']
                            if os.path.exists(file_path) and file_path.endswith(('.wav', '.mp3', '.flac')):
                                filename = os.path.basename(file_path)
                                # Ensure it's a SAVEE file
                                if not any(filename.lower().startswith(prefix) for prefix in ['a', 'd', 'f', 'h', 'n', 'sa', 'su']):
                                    continue
                                dest_path = os.path.join(self.local_path, filename)
                                if not os.path.exists(dest_path):
                                    import shutil
                                    shutil.copy2(file_path, dest_path)
                                    total_files += 1
                    except Exception as e:
                        self.logger.warning(f"Error processing example {idx} in {split_name}: {str(e)}")
                        continue
            
            self.logger.info(f"Successfully downloaded {total_files} SAVEE audio files")
            return total_files > 0
            
        except ImportError:
            self.logger.error("datasets library not installed. Please install: pip install datasets")
            return False
        except Exception as e:
            self.logger.error(f"Failed to download SAVEE dataset: {str(e)}", exc_info=True)
            return False
    
    def get_audio_files(self) -> List[str]:
        """Get all audio files from SAVEE dataset."""
        return find_audio_files(self.local_path)
