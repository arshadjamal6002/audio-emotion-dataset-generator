"""
Main entry point for the Audio Emotion Dataset Pipeline.
Orchestrates downloading, processing, and organizing audio emotion datasets.
"""
import os
import sys
from typing import Dict, List
from tqdm import tqdm

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from src.utils.logger import setup_logger
from src.utils.file_utils import (
    ensure_directory,
    generate_unique_filename,
    validate_audio_file,
    find_audio_files
)
from src.processors.audio_processor import process_audio, validate_audio_format
from src.processors.label_mapper import (
    extract_emotion_from_filename,
    extract_emotion_from_path,
    map_to_target_emotion,
    get_target_directory
)
from src.downloaders.ravdess_downloader import RAVDESSDownloader
from src.downloaders.crema_d_downloader import CREMADDownloader
from src.downloaders.tess_downloader import TESSDownloader
from src.downloaders.savee_downloader import SAVEEDownloader
from src.downloaders.esd_downloader import ESDDownloader

# Initialize logger
logger = setup_logger("MainPipeline", config.LOGS_DIR)

# Downloader mapping
DOWNLOADERS = {
    'ravdess': RAVDESSDownloader,
    'crema_d': CREMADDownloader,
    'tess': TESSDownloader,
    'savee': SAVEEDownloader,
    'esd': ESDDownloader
}

def initialize_directories():
    """Create all necessary directories."""
    logger.info("Initializing directories...")
    
    # Create output directories
    for emotion_dir in config.TARGET_DIRS.values():
        ensure_directory(emotion_dir)
    
    # Create data directories
    ensure_directory(config.RAW_DATA_DIR)
    ensure_directory(config.PROCESSED_DATA_DIR)
    ensure_directory(config.LOGS_DIR)
    
    logger.info("Directories initialized.")

def download_datasets():
    """Download all datasets."""
    logger.info("Starting dataset downloads...")
    
    download_results = {}
    
    for dataset_key in config.DATASETS.keys():
        logger.info(f"Processing {config.DATASETS[dataset_key]['name']}...")
        
        if dataset_key not in DOWNLOADERS:
            logger.warning(f"No downloader found for {dataset_key}. Skipping.")
            continue
        
        try:
            downloader = DOWNLOADERS[dataset_key](dataset_key)
            success = downloader.download()
            download_results[dataset_key] = success
            
            if success:
                logger.info(f"Successfully downloaded {config.DATASETS[dataset_key]['name']}")
            else:
                logger.warning(f"Download failed or incomplete for {config.DATASETS[dataset_key]['name']}")
        except Exception as e:
            logger.error(f"Error downloading {dataset_key}: {str(e)}")
            download_results[dataset_key] = False
    
    return download_results

def process_dataset(dataset_key: str) -> Dict[str, int]:
    """
    Process a single dataset: extract emotions, process audio, organize files.
    
    Args:
        dataset_key: Key from config.DATASETS
        
    Returns:
        Dictionary with emotion counts
    """
    dataset_config = config.DATASETS[dataset_key]
    dataset_name = dataset_config['name']
    
    logger.info(f"Processing {dataset_name}...")
    
    # Get downloader and audio files
    if dataset_key not in DOWNLOADERS:
        logger.warning(f"No downloader found for {dataset_key}. Skipping.")
        return {}
    
    downloader = DOWNLOADERS[dataset_key](dataset_key)
    audio_files = downloader.get_audio_files()
    
    if not audio_files:
        logger.warning(f"No audio files found for {dataset_name}")
        return {}
    
    logger.info(f"Found {len(audio_files)} audio files in {dataset_name}")
    
    emotion_counts = {emotion: 0 for emotion in config.TARGET_DIRS.keys()}
    processed_count = 0
    skipped_count = 0
    error_count = 0
    
    # Process each audio file
    for audio_file in tqdm(audio_files, desc=f"Processing {dataset_name}"):
        try:
            # Extract emotion from filename or path
            emotion = extract_emotion_from_filename(audio_file, dataset_config)
            if emotion is None:
                emotion = extract_emotion_from_path(audio_file, dataset_config)
            
            if emotion is None:
                logger.debug(f"Could not extract emotion from {audio_file}. Skipping.")
                skipped_count += 1
                continue
            
            # Map to target emotion
            target_emotion = map_to_target_emotion(emotion)
            
            if target_emotion is None:
                logger.debug(f"Emotion '{emotion}' is excluded. Skipping {audio_file}.")
                skipped_count += 1
                continue
            
            # Get target directory
            target_dir = get_target_directory(target_emotion)
            if target_dir is None:
                logger.warning(f"Invalid target emotion: {target_emotion}. Skipping.")
                skipped_count += 1
                continue
            
            # Generate unique filename
            original_filename = os.path.basename(audio_file)
            output_path = generate_unique_filename(dataset_name, original_filename, target_dir)
            
            # Process audio (normalize format, sample rate, channels)
            success, error_msg = process_audio(
                audio_file,
                output_path,
                target_sr=config.SAMPLE_RATE,
                target_channels=config.CHANNELS,
                target_format=config.AUDIO_FORMAT.upper()
            )
            
            if not success:
                logger.warning(f"Failed to process {audio_file}: {error_msg}")
                error_count += 1
                continue
            
            # Validate processed file
            is_valid, info = validate_audio_format(output_path, config.SAMPLE_RATE)
            if not is_valid:
                logger.warning(f"Processed file validation failed: {output_path}")
                error_count += 1
                continue
            
            emotion_counts[target_emotion] += 1
            processed_count += 1
            
        except Exception as e:
            logger.error(f"Error processing {audio_file}: {str(e)}")
            error_count += 1
            continue
    
    logger.info(
        f"{dataset_name} processing complete: "
        f"{processed_count} processed, {skipped_count} skipped, {error_count} errors"
    )
    
    return emotion_counts

def generate_summary(all_emotion_counts: Dict[str, Dict[str, int]]):
    """
    Generate and log summary statistics.
    
    Args:
        all_emotion_counts: Dictionary mapping dataset keys to emotion counts
    """
    logger.info("=" * 60)
    logger.info("DATASET PROCESSING SUMMARY")
    logger.info("=" * 60)
    
    # Aggregate counts
    total_counts = {emotion: 0 for emotion in config.TARGET_DIRS.keys()}
    
    for dataset_key, emotion_counts in all_emotion_counts.items():
        dataset_name = config.DATASETS[dataset_key]['name']
        logger.info(f"\n{dataset_name}:")
        for emotion, count in emotion_counts.items():
            logger.info(f"  {emotion}: {count}")
            total_counts[emotion] += count
    
    logger.info("\n" + "=" * 60)
    logger.info("TOTAL COUNTS:")
    for emotion, count in total_counts.items():
        logger.info(f"  {emotion}: {count}")
    
    total_files = sum(total_counts.values())
    logger.info(f"\nTotal files processed: {total_files}")
    logger.info("=" * 60)

def main():
    """Main pipeline execution."""
    logger.info("Starting Audio Emotion Dataset Pipeline")
    logger.info("=" * 60)
    
    try:
        # Initialize directories
        initialize_directories()
        
        # Download datasets
        download_results = download_datasets()
        
        # Process each dataset
        all_emotion_counts = {}
        
        for dataset_key in config.DATASETS.keys():
            if download_results.get(dataset_key, False) or os.path.exists(config.DATASETS[dataset_key]['local_path']):
                emotion_counts = process_dataset(dataset_key)
                all_emotion_counts[dataset_key] = emotion_counts
            else:
                logger.warning(
                    f"Skipping {config.DATASETS[dataset_key]['name']} - "
                    "download incomplete or files not found. "
                    "Please ensure dataset is downloaded manually if needed."
                )
        
        # Generate summary
        generate_summary(all_emotion_counts)
        
        logger.info("Pipeline completed successfully!")
        
    except Exception as e:
        logger.error(f"Pipeline failed with error: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()

