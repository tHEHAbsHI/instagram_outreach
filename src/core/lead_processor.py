"""
Lead Processor using Gemini AI to extract restaurant usernames from raw leads
Enhanced with username filtering against unified_message_tracking.json
"""

import os
import pandas as pd
import json
from typing import List, Dict, Any, Optional, Set
from loguru import logger
import google.generativeai as genai
import time


class LeadProcessor:
    """Process raw leads using Gemini AI to extract restaurant Instagram usernames"""
    
    def __init__(self, api_key: str, config: Optional[Dict[str, Any]] = None, tracking_file_path: str = "data/unified_message_tracking.json"):
        self.api_key = api_key
        self.config = config or {}
        self.tracking_file_path = tracking_file_path
        genai.configure(api_key=api_key)
        # Configure model with 5-minute timeout to prevent deadline exceeded errors
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        # Set generation config with longer timeout
        self.generation_config = genai.types.GenerationConfig(
            temperature=0.1,
            top_p=0.8,
            top_k=40,
        )
        
    def load_contacted_usernames(self) -> Set[str]:
        """
        Load usernames that have already been contacted from the tracking file
        
        Returns:
            Set of contacted usernames (lowercased for comparison)
        """
        contacted_usernames = set()
        status_counts = {}
        
        try:
            if os.path.exists(self.tracking_file_path):
                with open(self.tracking_file_path, 'r', encoding='utf-8') as f:
                    tracking_data = json.load(f)
                
                # Extract usernames from sent_messages regardless of status
                if 'sent_messages' in tracking_data:
                    for message_entry in tracking_data['sent_messages']:
                        if 'username' in message_entry:
                            username = message_entry['username'].lower().strip()
                            contacted_usernames.add(username)
                            
                            # Count statuses for logging purposes
                            if 'status' in message_entry:
                                status = message_entry['status'].lower().strip()
                                status_counts[status] = status_counts.get(status, 0) + 1
                
                logger.info(f"Loaded {len(contacted_usernames)} contacted usernames from {self.tracking_file_path}")
                logger.info(f"Status breakdown: {status_counts}")
                logger.debug(f"Sample contacted usernames: {list(contacted_usernames)[:5]}")
                
            else:
                logger.warning(f"Tracking file not found: {self.tracking_file_path}. Will proceed without filtering.")
                
        except Exception as e:
            logger.error(f"Failed to load contacted usernames from {self.tracking_file_path}: {str(e)}")
            logger.warning("Proceeding without username filtering")
            
        return contacted_usernames
    
    def load_processed_leads(self, output_file: str) -> Set[str]:
        """
        Load usernames that have already been processed from the output file
        
        Args:
            output_file: Path to the processed leads file
            
        Returns:
            Set of already processed usernames (lowercased for comparison)
        """
        processed_usernames = set()
        
        try:
            if os.path.exists(output_file):
                df = pd.read_csv(output_file)
                
                # Check if the file has the expected column
                if 'instagram_username' in df.columns:
                    for username in df['instagram_username']:
                        if pd.notna(username):  # Skip NaN values
                            processed_usernames.add(str(username).lower().strip())
                    
                    logger.info(f"Loaded {len(processed_usernames)} previously processed usernames from {output_file}")
                else:
                    logger.warning(f"Column 'instagram_username' not found in {output_file}")
                    
            else:
                logger.info(f"Processed leads file not found: {output_file}. Starting fresh.")
                
        except Exception as e:
            logger.error(f"Failed to load processed usernames from {output_file}: {str(e)}")
            logger.warning("Proceeding without processed leads filtering")
            
        return processed_usernames
    
    def filter_contacted_usernames(self, usernames: List[str]) -> List[str]:
        """
        Filter out usernames that have already been contacted
        
        Args:
            usernames: List of extracted usernames
            
        Returns:
            List of usernames that haven't been contacted yet
        """
        contacted_usernames = self.load_contacted_usernames()
        
        # Filter out already contacted usernames
        filtered_usernames = []
        skipped_count = 0
        
        for username in usernames:
            username_lower = username.lower().strip()
            if username_lower not in contacted_usernames:
                filtered_usernames.append(username)
            else:
                skipped_count += 1
                logger.debug(f"Skipping already contacted username: {username}")
        
        logger.info(f"Filtered usernames: {len(filtered_usernames)} new, {skipped_count} already contacted")
        return filtered_usernames
    
    def filter_processed_usernames(self, usernames: List[str], output_file: str) -> List[str]:
        """
        Filter out usernames that have already been processed
        
        Args:
            usernames: List of extracted usernames
            output_file: Path to the processed leads file
            
        Returns:
            List of usernames that haven't been processed yet
        """
        processed_usernames = self.load_processed_leads(output_file)
        
        # Filter out already processed usernames
        filtered_usernames = []
        skipped_count = 0
        
        for username in usernames:
            username_lower = username.lower().strip()
            if username_lower not in processed_usernames:
                filtered_usernames.append(username)
            else:
                skipped_count += 1
                logger.debug(f"Skipping already processed username: {username}")
        
        logger.info(f"Processed leads filtering: {len(filtered_usernames)} new, {skipped_count} already processed")
        return filtered_usernames
        
    def extract_restaurant_usernames(self, csv_file_path: str, max_retries: int = 3, filter_contacted: bool = True) -> List[str]:
        """
        Extract restaurant usernames from CSV using Gemini AI with retry logic
        
        Args:
            csv_file_path: Path to CSV file containing Instagram data
            max_retries: Maximum number of retry attempts (default: 3)
            filter_contacted: Whether to filter out already contacted usernames (default: True)
            
        Returns:
            List of restaurant usernames (filtered if filter_contacted=True)
        """
        for attempt in range(max_retries):
            try:
                # Read CSV file
                df = pd.read_csv(csv_file_path)
                logger.info(f"Reading CSV file: {csv_file_path} with {len(df)} rows and {len(df.columns)} columns")
                
                # Convert DataFrame to CSV string for Gemini
                csv_content = df.to_csv(index=False)
                logger.debug(f"CSV content length: {len(csv_content)} characters")
                
                # Create the prompt
                prompt = f"""Please analyze this CSV data and extract restaurant usernames. Return ONLY a JSON array of usernames.

CSV Data:
{csv_content}

Instructions:
1. Check ALL columns in the CSV for usernames, not just the first two
2. For the first two columns (username, bio): Use standard restaurant identification
3. For additional columns: Be MORE STRICT - only extract usernames that are clearly restaurants/food businesses
4. Look for keywords like: restaurant, cafe, food, pizza, burger, taco, coffee, bakery, etc.
5. Ignore bloggers, influencers, personal accounts, or non-food businesses
6. Return usernames without @ symbol
7. Remove duplicates if the same username appears in multiple columns
8. Be strict its better to have less leads of higher quality then more leads of lower quality
9. If you are not sure about the username, skip it
10. Do not add home bakers from countries like India, Pakistan, etc. Developing countries are not a good target market.

Return format: ["username1", "username2", "username3"]
"""
                logger.info(f"Sending prompt to Gemini AI (prompt length: {len(prompt)} characters)")
                
                # Generate response with longer timeout
                logger.info("Calling Gemini API...")
                response = self.model.generate_content(
                    prompt,
                    generation_config=self.generation_config
                )
                logger.info(f"Received response from Gemini API. Response type: {type(response)}")
                
                # Log the entire response structure for debugging
                logger.info(f"Response attributes: {dir(response)}")
                logger.info(f"Response has candidates: {hasattr(response, 'candidates')}")
                logger.info(f"Response has parts: {hasattr(response, 'parts')}")
                # Don't check hasattr(response, 'text') as it triggers ValueError
                
                if hasattr(response, 'candidates'):
                    logger.info(f"Response.candidates: {response.candidates}")
                    if response.candidates:
                        logger.info(f"First candidate: {response.candidates[0]}")
                        if hasattr(response.candidates[0], 'content'):
                            logger.info(f"First candidate content: {response.candidates[0].content}")
                            if hasattr(response.candidates[0].content, 'parts'):
                                logger.info(f"First candidate content parts: {response.candidates[0].content.parts}")
                
                if hasattr(response, 'parts'):
                    logger.info(f"Response.parts: {response.parts}")
                    if response.parts:
                        logger.info(f"First part: {response.parts[0]}")
                        logger.info(f"First part attributes: {dir(response.parts[0])}")
                
                # Parse JSON response - use the recommended approach from the error message
                text = None
                
                # Try the recommended approach: response.candidates[0].content.parts[0].text
                try:
                    if (hasattr(response, 'candidates') and response.candidates and 
                        hasattr(response.candidates[0], 'content') and 
                        hasattr(response.candidates[0].content, 'parts') and 
                        response.candidates[0].content.parts):
                        text = response.candidates[0].content.parts[0].text.strip()
                        logger.info(f"Using response.candidates[0].content.parts[0].text format. Response text length: {len(text)} characters")
                except Exception as e:
                    logger.info(f"response.candidates approach failed: {str(e)}. Trying response.parts")
                
                # Fall back to response.parts[0].text if candidates approach failed
                if not text and hasattr(response, 'parts') and response.parts:
                    try:
                        text = response.parts[0].text.strip()
                        logger.info(f"Using response.parts[0].text format. Response text length: {len(text)} characters")
                    except Exception as e:
                        logger.info(f"response.parts approach failed: {str(e)}")
                
                if not text:
                    logger.error(f"No text response from Gemini AI. Response: {response}")
                    logger.error(f"Response type: {type(response)}")
                    if hasattr(response, 'parts'):
                        logger.error(f"Response.parts: {response.parts}")
                    raise Exception("No response text available")
                
                if text:
                    logger.debug(f"Response text preview: {text[:200]}...")
                    
                    if text.startswith('[') and text.endswith(']'):
                        usernames = json.loads(text)
                        logger.info(f"Successfully parsed JSON array with {len(usernames)} usernames")
                    else:
                        # Try to extract JSON from the response
                        start = text.find('[')
                        end = text.rfind(']') + 1
                        if start != -1 and end != 0:
                            json_text = text[start:end]
                            logger.info(f"Extracted JSON from response: {json_text[:100]}...")
                            usernames = json.loads(json_text)
                            logger.info(f"Successfully parsed extracted JSON with {len(usernames)} usernames")
                        else:
                            logger.error(f"Could not parse JSON response. Full response: {text}")
                            raise Exception("Could not parse JSON response")
                    
                    # Clean usernames (remove @ if present), remove duplicates, and filter out usernames with spaces
                    clean_usernames = []
                    seen_usernames = set()
                    for username in usernames:
                        if isinstance(username, str):
                            clean_username = username.strip().lstrip('@').lower()
                            # Skip usernames with spaces
                            if clean_username and ' ' not in clean_username and clean_username not in seen_usernames:
                                clean_usernames.append(clean_username)
                                seen_usernames.add(clean_username)
                    
                    logger.info(f"Extracted {len(clean_usernames)} unique restaurant usernames before filtering")
                    
                    # Filter out already contacted usernames if requested
                    if filter_contacted:
                        clean_usernames = self.filter_contacted_usernames(clean_usernames)
                        logger.info(f"After filtering contacted users: {len(clean_usernames)} new usernames remain")
                    
                    return clean_usernames
                else:
                    logger.error("Response text is empty or None")
                    raise Exception("Response text is empty or None")
                    
            except Exception as e:
                logger.error(f"Failed to extract usernames (attempt {attempt + 1}/{max_retries}): {str(e)}")
                logger.error(f"Exception type: {type(e)}")
                import traceback
                logger.error(f"Full traceback: {traceback.format_exc()}")
                
                # If this is not the last attempt, wait and retry
                if attempt < max_retries - 1:
                    wait_time = 60  # 1 minute
                    logger.info(f"Waiting {wait_time} seconds before retry (attempt {attempt + 2}/{max_retries})...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"All {max_retries} attempts failed. Giving up.")
                    return []
        
        return []
    
    def split_csv_into_chunks(self, csv_file_path: str, chunk_size: int = 100) -> List[str]:
        """
        Split a large CSV file into smaller chunks
        
        Args:
            csv_file_path: Path to the large CSV file
            chunk_size: Number of rows per chunk (default: 100)
            
        Returns:
            List of temporary chunk file paths
        """
        try:
            # Read the full CSV
            df = pd.read_csv(csv_file_path)
            total_rows = len(df)
            logger.info(f"Splitting {total_rows} rows into chunks of {chunk_size}")
            
            chunk_files = []
            
            # Split into chunks
            for i in range(0, total_rows, chunk_size):
                chunk_df = df.iloc[i:i + chunk_size]
                chunk_file = f"temp_chunk_{i//chunk_size + 1}.csv"
                chunk_path = os.path.join(os.path.dirname(csv_file_path), chunk_file)
                
                # Save chunk to temporary file
                chunk_df.to_csv(chunk_path, index=False)
                chunk_files.append(chunk_path)
                
                logger.info(f"Created chunk {i//chunk_size + 1}: {len(chunk_df)} rows -> {chunk_path}")
            
            return chunk_files
            
        except Exception as e:
            logger.error(f"Failed to split CSV into chunks: {str(e)}")
            raise
    
    def cleanup_temp_files(self, temp_files: List[str]) -> None:
        """
        Clean up temporary chunk files
        
        Args:
            temp_files: List of temporary file paths to delete
        """
        for temp_file in temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                    logger.debug(f"Cleaned up temporary file: {temp_file}")
            except Exception as e:
                logger.warning(f"Failed to clean up {temp_file}: {str(e)}")
    
    def batch_process(self, input_file: str, output_file: str, chunk_size: int = 100, filter_contacted: bool = True, 
                     append_mode: bool = True) -> str:
        """
        Process a CSV file and extract restaurant usernames using chunked processing for large files
        
        Args:
            input_file: Path to input CSV file
            output_file: Path to save extracted usernames
            chunk_size: Number of rows per chunk (default: 100)
            filter_contacted: Whether to filter out already contacted usernames (default: True)
            append_mode: If True, append to existing output file; if False, overwrite (default: True)
            
        Returns:
            Path to output file
        """
        try:
            # Check file size to determine if chunking is needed
            df = pd.read_csv(input_file)
            total_rows = len(df)
            
            if total_rows <= chunk_size:
                # Small file - process normally
                logger.info(f"Processing small file ({total_rows} rows) without chunking")
                usernames = self.extract_restaurant_usernames(input_file, filter_contacted=filter_contacted)
            else:
                # Large file - use chunked processing
                logger.info(f"Processing large file ({total_rows} rows) with chunking (chunk_size: {chunk_size})")
                usernames = self.batch_process_chunked(input_file, chunk_size, filter_contacted=filter_contacted)
            
            # Filter out usernames already in processed leads file (if append_mode is True)
            if append_mode:
                usernames = self.filter_processed_usernames(usernames, output_file)
            
            # Handle output file creation/appending
            if append_mode and os.path.exists(output_file):
                # Append to existing file
                logger.info(f"Appending {len(usernames)} new usernames to existing file: {output_file}")
                
                if usernames:  # Only append if we have new usernames
                    new_df = pd.DataFrame({"instagram_username": usernames})
                    new_df.to_csv(output_file, mode='a', header=False, index=False)
                    logger.info(f"Successfully appended {len(usernames)} usernames to {output_file}")
                else:
                    logger.info("No new usernames to append")
                    
            else:
                # Create new file or overwrite existing
                action = "Overwriting" if os.path.exists(output_file) else "Creating"
                logger.info(f"{action} file with {len(usernames)} usernames: {output_file}")
                
                df = pd.DataFrame({"instagram_username": usernames})
                df.to_csv(output_file, index=False)
                logger.info(f"Successfully saved {len(usernames)} usernames to {output_file}")
            
            return output_file
            
        except Exception as e:
            logger.error(f"Batch processing failed: {str(e)}")
            raise
    
    def batch_process_chunked(self, input_file: str, chunk_size: int = 100, filter_contacted: bool = True) -> List[str]:
        """
        Process a large CSV file in chunks
        
        Args:
            input_file: Path to input CSV file
            chunk_size: Number of rows per chunk (default: 100)
            filter_contacted: Whether to filter out already contacted usernames (default: True)
            
        Returns:
            List of all extracted usernames (filtered if filter_contacted=True)
        """
        temp_files = []
        all_usernames = []
        
        try:
            # Split the file into chunks
            temp_files = self.split_csv_into_chunks(input_file, chunk_size)
            logger.info(f"Split file into {len(temp_files)} chunks")
            
            # Process each chunk
            for i, chunk_file in enumerate(temp_files, 1):
                logger.info(f"Processing chunk {i}/{len(temp_files)}: {chunk_file}")
                
                # Check file size and content
                try:
                    chunk_df = pd.read_csv(chunk_file)
                    logger.info(f"Chunk {i}: {len(chunk_df)} rows, {len(chunk_df.columns)} columns")
                    logger.debug(f"Chunk {i} columns: {list(chunk_df.columns)}")
                    
                    # Check if chunk has any data
                    if len(chunk_df) == 0:
                        logger.warning(f"Chunk {i} is empty, skipping")
                        continue
                        
                except Exception as e:
                    logger.error(f"Failed to read chunk {i} file: {str(e)}")
                    continue
                
                try:
                    logger.info(f"Starting Gemini API call for chunk {i}...")
                    chunk_usernames = self.extract_restaurant_usernames(chunk_file, filter_contacted=filter_contacted)
                    all_usernames.extend(chunk_usernames)
                    logger.info(f"Chunk {i}: Successfully extracted {len(chunk_usernames)} usernames")
                    
                except Exception as e:
                    logger.error(f"Failed to process chunk {i}: {str(e)}")
                    logger.error(f"Exception type: {type(e)}")
                    import traceback
                    logger.error(f"Chunk {i} full traceback: {traceback.format_exc()}")
                    continue
            
            # Remove duplicates from all usernames and apply final filtering if needed
            unique_usernames = list(set(all_usernames))
            logger.info(f"Total unique usernames extracted: {len(unique_usernames)} (from {len(all_usernames)} total)")
            
            # Apply final filtering for contacted usernames if needed
            if filter_contacted:
                # Note: filtering is already done per chunk, but this ensures no duplicates slipped through
                final_usernames = self.filter_contacted_usernames(unique_usernames)
                logger.info(f"Final filtering: {len(final_usernames)} usernames after removing contacted users")
                return final_usernames
            
            return unique_usernames
            
        finally:
            # Clean up temporary files
            logger.info(f"Cleaning up {len(temp_files)} temporary files...")
            self.cleanup_temp_files(temp_files)
    
    def get_contacted_usernames_stats(self) -> Dict[str, Any]:
        """
        Get statistics about contacted usernames
        
        Returns:
            Dictionary with statistics about the tracking file
        """
        try:
            contacted_usernames = self.load_contacted_usernames()
            
            if os.path.exists(self.tracking_file_path):
                with open(self.tracking_file_path, 'r', encoding='utf-8') as f:
                    tracking_data = json.load(f)
                
                stats = {
                    "total_contacted_usernames": len(contacted_usernames),
                    "total_sent_messages": len(tracking_data.get('sent_messages', [])),
                    "tracking_file_exists": True,
                    "tracking_file_path": self.tracking_file_path,
                    "last_reset": tracking_data.get('last_reset', 'Unknown'),
                    "timezone": tracking_data.get('timezone', 'Unknown')
                }
                
                # Count by status
                status_counts = {}
                for message in tracking_data.get('sent_messages', []):
                    status = message.get('status', 'unknown')
                    status_counts[status] = status_counts.get(status, 0) + 1
                
                stats["status_breakdown"] = status_counts
                
                return stats
            else:
                return {
                    "total_contacted_usernames": 0,
                    "total_sent_messages": 0,
                    "tracking_file_exists": False,
                    "tracking_file_path": self.tracking_file_path,
                    "error": "Tracking file not found"
                }
                
        except Exception as e:
            return {
                "error": f"Failed to get stats: {str(e)}",
                "tracking_file_path": self.tracking_file_path
            }