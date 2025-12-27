"""
Label mapping module for converting dataset-specific emotion labels
to target emotion categories.
"""
import re
import os
from typing import Optional, Dict
import config

def extract_emotion_from_filename(filename: str, dataset_config: Dict) -> Optional[str]:
    """
    Extract emotion label from filename based on dataset-specific patterns.
    
    Args:
        filename: Audio filename
        dataset_config: Dataset configuration from config.py
        
    Returns:
        Emotion label or None if not found
    """
    filename = os.path.basename(filename)
    
    # RAVDESS: Format is XX-XX-XX-XX-XX-XX-XX.wav
    # Third field (index 2) is emotion
    if dataset_config['name'] == 'RAVDESS':
        pattern = r'(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})\.wav'
        match = re.match(pattern, filename)
        if match:
            emotion_code = match.group(3)  # Third field
            return dataset_config['emotion_map'].get(emotion_code)
    
    # CREMA-D: Format is XXXX_XXX_XXX_XXX.wav
    # Third field is emotion
    elif dataset_config['name'] == 'CREMA-D':
        pattern = r'(\d+)_([A-Z]+)_([A-Z]+)_([A-Z]+)\.wav'
        match = re.match(pattern, filename)
        if match:
            emotion_code = match.group(3)  # Third field
            return dataset_config['emotion_map'].get(emotion_code)
    
    # TESS: Format is OAF_XXX_emotion.wav or YAF_XXX_emotion.wav
    elif dataset_config['name'] == 'TESS':
        pattern = r'OAF_[a-z]+_([a-z]+)\.wav|YAF_[a-z]+_([a-z]+)\.wav'
        match = re.match(pattern, filename)
        if match:
            emotion = match.group(1) or match.group(2)
            return dataset_config['emotion_map'].get(emotion)
    
    # SAVEE: Format is emotionXX.wav
    elif dataset_config['name'] == 'SAVEE':
        pattern = r'([a-z]+)\d+\.wav'
        match = re.match(pattern, filename)
        if match:
            emotion_code = match.group(1)
            return dataset_config['emotion_map'].get(emotion_code)
    
    # ESD: Emotion is in directory structure
    # Format: .../Emotion/.../file.wav
    elif dataset_config['name'] == 'ESD':
        # Extract from path, not just filename
        # This will be handled differently in the downloader
        pass
    
    return None

def extract_emotion_from_path(file_path: str, dataset_config: Dict) -> Optional[str]:
    """
    Extract emotion label from file path (for datasets like ESD with directory structure).
    
    Args:
        file_path: Full path to audio file
        dataset_config: Dataset configuration from config.py
        
    Returns:
        Emotion label or None if not found
    """
    if dataset_config['name'] == 'ESD':
        # ESD structure: .../Emotion/Speaker/.../file.wav
        path_parts = file_path.split(os.sep)
        for part in path_parts:
            if part in dataset_config['emotion_map']:
                return dataset_config['emotion_map'].get(part)
    
    return None

def map_to_target_emotion(emotion: Optional[str]) -> Optional[str]:
    """
    Map intermediate emotion to target emotion category.
    Filters out excluded emotions.
    
    Args:
        emotion: Intermediate emotion label
        
    Returns:
        Target emotion category or None if excluded
    """
    if emotion is None:
        return None
    
    # Check if emotion is excluded
    if emotion.lower() in [e.lower() for e in config.EXCLUDE_EMOTIONS]:
        return None
    
    # Map to target emotion
    target = config.FINAL_EMOTION_MAP.get(emotion.lower())
    
    return target

def get_target_directory(emotion: Optional[str]) -> Optional[str]:
    """
    Get target directory path for a given emotion.
    
    Args:
        emotion: Target emotion category
        
    Returns:
        Target directory path or None if emotion is invalid
    """
    if emotion is None:
        return None
    
    return config.TARGET_DIRS.get(emotion)

