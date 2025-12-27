"""
Audio processing module for normalizing audio files.
Converts audio to standard format: WAV, 16kHz, Mono.
"""
import os
import librosa
import soundfile as sf
import numpy as np
from typing import Tuple, Optional

def process_audio(
    input_path: str,
    output_path: str,
    target_sr: int = 16000,
    target_channels: int = 1,
    target_format: str = 'WAV'
) -> Tuple[bool, Optional[str]]:
    """
    Process audio file to standard format.
    
    Args:
        input_path: Path to input audio file
        output_path: Path to save processed audio
        target_sr: Target sample rate (default: 16000)
        target_channels: Target number of channels (default: 1 for mono)
        target_format: Target audio format (default: 'WAV')
        
    Returns:
        Tuple of (success: bool, error_message: Optional[str])
    """
    try:
        # Load audio file
        # sr=None to preserve original sample rate
        # mono=False to preserve original channels
        audio, sr = librosa.load(input_path, sr=None, mono=False)
        
        # Convert to mono if needed
        if target_channels == 1:
            if audio.ndim > 1:
                # If stereo or multi-channel, convert to mono
                audio = librosa.to_mono(audio)
            elif audio.ndim == 1:
                # Already mono
                pass
        else:
            # Keep original channels if not targeting mono
            if audio.ndim == 1:
                # If mono but target is stereo, duplicate channel
                audio = np.stack([audio, audio], axis=0)
        
        # Resample if needed
        if sr != target_sr:
            audio = librosa.resample(audio, orig_sr=sr, target_sr=target_sr)
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Save processed audio
        sf.write(output_path, audio, target_sr, format=target_format)
        
        return True, None
        
    except Exception as e:
        error_msg = f"Error processing {input_path}: {str(e)}"
        return False, error_msg

def validate_audio_format(file_path: str, expected_sr: int = 16000) -> Tuple[bool, dict]:
    """
    Validate that an audio file matches expected format.
    
    Args:
        file_path: Path to audio file
        expected_sr: Expected sample rate
        
    Returns:
        Tuple of (is_valid: bool, info: dict with file info)
    """
    try:
        info = sf.info(file_path)
        is_valid = (
            info.samplerate == expected_sr and
            info.channels == 1 and
            info.format == 'WAV'
        )
        
        return is_valid, {
            'sample_rate': info.samplerate,
            'channels': info.channels,
            'format': info.format,
            'duration': info.duration,
            'frames': info.frames
        }
    except Exception as e:
        return False, {'error': str(e)}

