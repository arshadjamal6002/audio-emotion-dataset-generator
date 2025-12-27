"""
File utility functions for handling file operations, collisions, and validation.
"""
import os
import shutil
import hashlib
from typing import Optional

def ensure_directory(path: str) -> None:
    """
    Create directory if it doesn't exist.
    
    Args:
        path: Directory path to create
    """
    os.makedirs(path, exist_ok=True)

def generate_unique_filename(dataset_name: str, original_filename: str, target_dir: str) -> str:
    """
    Generate a unique filename with dataset prefix to avoid collisions.
    Format: {DATASET}_{original_filename}.wav
    
    Args:
        dataset_name: Name of the dataset (e.g., 'RAVDESS')
        original_filename: Original filename without extension
        target_dir: Target directory where file will be saved
        
    Returns:
        Unique filename with full path
    """
    # Remove extension if present
    base_name = os.path.splitext(original_filename)[0]
    
    # Create new filename with dataset prefix
    new_filename = f"{dataset_name}_{base_name}.wav"
    output_path = os.path.join(target_dir, new_filename)
    
    # If file already exists, add a counter
    counter = 1
    while os.path.exists(output_path):
        new_filename = f"{dataset_name}_{base_name}_{counter}.wav"
        output_path = os.path.join(target_dir, new_filename)
        counter += 1
    
    return output_path

def validate_audio_file(file_path: str) -> bool:
    """
    Validate that an audio file exists and is readable.
    
    Args:
        file_path: Path to audio file
        
    Returns:
        True if file is valid, False otherwise
    """
    if not os.path.exists(file_path):
        return False
    
    if not os.path.isfile(file_path):
        return False
    
    # Check file size (should be > 0)
    if os.path.getsize(file_path) == 0:
        return False
    
    return True

def get_file_hash(file_path: str) -> Optional[str]:
    """
    Calculate MD5 hash of a file for integrity checking.
    
    Args:
        file_path: Path to file
        
    Returns:
        MD5 hash string or None if file doesn't exist
    """
    if not os.path.exists(file_path):
        return None
    
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception:
        return None

def find_audio_files(directory: str, extensions: tuple = ('.wav', '.mp3', '.flac', '.m4a')) -> list:
    """
    Recursively find all audio files in a directory.
    
    Args:
        directory: Directory to search
        extensions: Tuple of file extensions to include
        
    Returns:
        List of audio file paths
    """
    audio_files = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.lower().endswith(extensions):
                audio_files.append(os.path.join(root, file))
    return audio_files

def copy_file_safe(source: str, destination: str) -> bool:
    """
    Safely copy a file, creating parent directories if needed.
    
    Args:
        source: Source file path
        destination: Destination file path
        
    Returns:
        True if successful, False otherwise
    """
    try:
        ensure_directory(os.path.dirname(destination))
        shutil.copy2(source, destination)
        return True
    except Exception:
        return False

