"""
CSV Handler for managing lead data and analytics
"""

import pandas as pd
import os
from typing import List, Dict, Any, Optional
from loguru import logger


class CSVHandler:
    """Handle CSV file operations for leads and analytics"""
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = base_dir
        self.raw_leads_dir = os.path.join(base_dir, "raw_leads")
        self.processed_leads_dir = os.path.join(base_dir, "processed_leads")
        self.analytics_dir = os.path.join(base_dir, "analytics")
        self.config_dir = os.path.join(base_dir, "config")
        
        # Create directories if they don't exist
        self._ensure_directories()
    
    def _ensure_directories(self) -> None:
        """Ensure all necessary directories exist"""
        directories = [
            self.raw_leads_dir,
            self.processed_leads_dir,
            self.analytics_dir,
            self.config_dir
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")
    
    def save_raw_leads(self, leads: List[Dict[str, Any]], filename: str) -> str:
        """
        Save raw leads to CSV file
        
        Args:
            leads: List of lead dictionaries
            filename: Name of the CSV file
            
        Returns:
            Full path to saved file
        """
        filepath = os.path.join(self.raw_leads_dir, filename)
        
        try:
            df = pd.DataFrame(leads)
            df.to_csv(filepath, index=False)
            logger.info(f"Saved {len(leads)} raw leads to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save raw leads: {str(e)}")
            raise
    
    def load_raw_leads(self, filename: str) -> List[Dict[str, Any]]:
        """
        Load raw leads from CSV file
        
        Args:
            filename: Name of the CSV file
            
        Returns:
            List of lead dictionaries
        """
        filepath = os.path.join(self.raw_leads_dir, filename)
        
        try:
            df = pd.read_csv(filepath)
            leads = df.to_dict('records')
            logger.info(f"Loaded {len(leads)} raw leads from {filepath}")
            return leads
            
        except Exception as e:
            logger.error(f"Failed to load raw leads: {str(e)}")
            raise
    
    def save_processed_leads(self, leads: List[Dict[str, Any]], filename: str) -> str:
        """
        Save processed leads to CSV file
        
        Args:
            leads: List of processed lead dictionaries
            filename: Name of the CSV file
            
        Returns:
            Full path to saved file
        """
        filepath = os.path.join(self.processed_leads_dir, filename)
        
        try:
            df = pd.DataFrame(leads)
            df.to_csv(filepath, index=False)
            logger.info(f"Saved {len(leads)} processed leads to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save processed leads: {str(e)}")
            raise
    
    def load_processed_leads(self, filename: str) -> List[Dict[str, Any]]:
        """
        Load processed leads from CSV file
        
        Args:
            filename: Name of the CSV file
            
        Returns:
            List of processed lead dictionaries
        """
        # Look in the main data folder instead of processed_leads subfolder
        filepath = os.path.join(self.base_dir, filename)
        
        try:
            if not os.path.exists(filepath):
                logger.warning(f"Processed leads file not found: {filepath}")
                return []
                
            df = pd.read_csv(filepath)
            leads = df.to_dict('records')
            logger.info(f"Loaded {len(leads)} processed leads from {filepath}")
            return leads
            
        except Exception as e:
            logger.error(f"Failed to load processed leads: {str(e)}")
            raise
    
    def save_analytics(self, data: Dict[str, Any], filename: str) -> str:
        """
        Save analytics data to CSV file
        
        Args:
            data: Analytics data dictionary
            filename: Name of the CSV file
            
        Returns:
            Full path to saved file
        """
        filepath = os.path.join(self.analytics_dir, filename)
        
        try:
            # Convert data to DataFrame format
            if isinstance(data, dict):
                df = pd.DataFrame([data])
            else:
                df = pd.DataFrame(data)
                
            df.to_csv(filepath, index=False)
            logger.info(f"Saved analytics data to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Failed to save analytics: {str(e)}")
            raise
    
    def load_analytics(self, filename: str) -> List[Dict[str, Any]]:
        """
        Load analytics data from CSV file
        
        Args:
            filename: Name of the CSV file
            
        Returns:
            List of analytics data dictionaries
        """
        filepath = os.path.join(self.analytics_dir, filename)
        
        try:
            df = pd.read_csv(filepath)
            data = df.to_dict('records')
            logger.info(f"Loaded analytics data from {filepath}")
            return data
            
        except Exception as e:
            logger.error(f"Failed to load analytics: {str(e)}")
            raise
    
    def list_files(self, directory: str) -> List[str]:
        """
        List all CSV files in a directory
        
        Args:
            directory: Directory to list files from
            
        Returns:
            List of CSV filenames
        """
        dir_path = getattr(self, f"{directory}_dir")
        
        try:
            files = [f for f in os.listdir(dir_path) if f.endswith('.csv')]
            logger.debug(f"Found {len(files)} CSV files in {dir_path}")
            return files
            
        except Exception as e:
            logger.error(f"Failed to list files in {dir_path}: {str(e)}")
            return []
    
    def get_file_info(self, filepath: str) -> Dict[str, Any]:
        """
        Get information about a CSV file
        
        Args:
            filepath: Path to the CSV file
            
        Returns:
            Dictionary with file information
        """
        try:
            df = pd.read_csv(filepath)
            file_stats = os.stat(filepath)
            
            return {
                'filename': os.path.basename(filepath),
                'filepath': filepath,
                'rows': len(df),
                'columns': list(df.columns),
                'size_bytes': file_stats.st_size,
                'modified_time': pd.Timestamp(file_stats.st_mtime, unit='s')
            }
            
        except Exception as e:
            logger.error(f"Failed to get file info for {filepath}: {str(e)}")
            raise 