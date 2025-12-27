"""
TESS dataset downloader using Hugging Face datasets library.
Fully automated download without manual intervention.
"""
import os
import soundfile as sf
from typing import List
from src.downloaders.base_downloader import BaseDownloader
from src.utils.file_utils import find_audio_files

class TESSDownloader(BaseDownloader):
    """Downloader for TESS dataset from Hugging Face."""
    
    def download(self) -> bool:
        """
        Download TESS dataset from Hugging Face.
        Fully automated using datasets library.
        """
        if self.is_downloaded():
            self.logger.info("TESS dataset already downloaded. Skipping.")
            return True
        
        self.ensure_directory()
        
        try:
            from datasets import load_dataset
            
            huggingface_repo = self.config.get('huggingface_repo', 'Ren/tess-emotion-speech')
            self.logger.info(f"Downloading TESS dataset from Hugging Face: {huggingface_repo}")
            
            # Load dataset from Hugging Face
            # Try to load the dataset - it may have different splits
            dataset = None
            used_repo = None
            
            repos_to_try = [
                huggingface_repo,
                'hughlan1214/SER'  # Combined dataset as fallback
            ]
            
            for repo in repos_to_try:
                try:
                    self.logger.info(f"Attempting to load from: {repo}")
                    dataset = load_dataset(repo, trust_remote_code=True)
                    used_repo = repo
                    self.logger.info(f"Successfully loaded dataset from {repo}")
                    break
                except Exception as e:
                    self.logger.warning(f"Failed to load {repo}: {str(e)}")
                    continue
            
            if dataset is None:
                self.logger.error("Failed to download TESS from all attempted repositories")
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
            
            # If using combined dataset, filter for TESS
            if used_repo and 'hughlan1214/SER' in used_repo:
                self.logger.info("Filtering TESS files from combined dataset...")
                # Filter by dataset name or filename pattern
                filtered_dataset = {}
                for split_name, split_data in dataset.items():
                    if hasattr(split_data, 'filter'):
                        # Filter for TESS files
                        try:
                            filtered = split_data.filter(lambda x: 'tess' in str(x.get('dataset', '')).lower() or 
                                                                   'tess' in str(x.get('path', '')).lower() or
                                                                   'tess' in str(x.get('file', '')).lower() or
                                                                   'OAF' in str(x.get('path', '')) or 
                                                                   'YAF' in str(x.get('path', '')))
                            filtered_dataset[split_name] = filtered
                        except Exception as e:
                            self.logger.warning(f"Could not use filter method: {str(e)}, using manual filtering")
                            # Manual filtering fallback
                            filtered_list = []
                            for example in split_data:
                                dataset_name = str(example.get('dataset', '')).lower()
                                file_path = str(example.get('path', example.get('file', ''))).lower()
                                if 'tess' in dataset_name or 'tess' in file_path or 'OAF' in str(example.get('path', '')) or 'YAF' in str(example.get('path', '')):
                                    filtered_list.append(example)
                            filtered_dataset[split_name] = filtered_list
                    else:
                        # Manual filtering
                        filtered_list = []
                        for example in split_data:
                            dataset_name = str(example.get('dataset', '')).lower()
                            file_path = str(example.get('path', example.get('file', ''))).lower()
                            if 'tess' in dataset_name or 'tess' in file_path or 'OAF' in str(example.get('path', '')) or 'YAF' in str(example.get('path', '')):
                                filtered_list.append(example)
                        filtered_dataset[split_name] = filtered_list
                dataset = filtered_dataset
            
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
                                        dest_path = os.path.join(self.local_path, filename)
                                        if not os.path.exists(dest_path):
                                            import shutil
                                            shutil.copy2(audio_path, dest_path)
                                            total_files += 1
                                elif 'array' in audio_data:
                                    # Audio array - save it
                                    audio_array = audio_data['array']
                                    sr = audio_data.get('sampling_rate', 16000)
                                    filename = f"tess_{split_name}_{idx:05d}.wav"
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
                                dest_path = os.path.join(self.local_path, filename)
                                if not os.path.exists(dest_path):
                                    import shutil
                                    shutil.copy2(file_path, dest_path)
                                    total_files += 1
                    except Exception as e:
                        self.logger.warning(f"Error processing example {idx} in {split_name}: {str(e)}")
                        continue
            
            self.logger.info(f"Successfully downloaded {total_files} TESS audio files")
            return total_files > 0
            
        except ImportError:
            self.logger.error("datasets library not installed. Please install: pip install datasets")
            return False
        except Exception as e:
            self.logger.error(f"Failed to download TESS dataset: {str(e)}", exc_info=True)
            return False
    
    def get_audio_files(self) -> List[str]:
        """Get all audio files from TESS dataset."""
        return find_audio_files(self.local_path)
