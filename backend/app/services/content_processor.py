"""
Content Processing Service
Handles text extraction from various sources and formats
"""

import logging
import requests
from bs4 import BeautifulSoup
import PyPDF2
from docx import Document
import yt_dlp
import tempfile
import os
from typing import List, Dict, Any, Optional
import re
from urllib.parse import urlparse
import aiofiles
from pathlib import Path

logger = logging.getLogger(__name__)

class ContentProcessor:
    """Processes content from various sources"""
    
    def __init__(self):
        self.supported_extensions = {'.pdf', '.docx', '.txt'}
        
    async def extract_text_from_file(self, file_path: str, file_type: str) -> str:
        """Extract text from uploaded files"""
        try:
            if file_type.lower() == 'pdf':
                return await self._extract_from_pdf(file_path)
            elif file_type.lower() == 'docx':
                return await self._extract_from_docx(file_path)
            elif file_type.lower() == 'txt':
                return await self._extract_from_txt(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
        except Exception as e:
            logger.error(f"Error extracting text from {file_type} file: {str(e)}")
            raise
    
    async def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            logger.error(f"Error reading PDF: {str(e)}")
            raise
    
    async def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text.strip()
        except Exception as e:
            logger.error(f"Error reading DOCX: {str(e)}")
            raise
    
    async def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
                content = await file.read()
            return content.strip()
        except Exception as e:
            logger.error(f"Error reading TXT: {str(e)}")
            raise
    
    async def extract_from_url(self, url: str) -> Dict[str, Any]:
        """Extract content from web URL"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else "No title found"
            
            # Extract main content
            content_selectors = [
                'article', 'main', '.content', '.post-content', 
                '.entry-content', '.article-content', '.story-body'
            ]
            
            content_text = ""
            for selector in content_selectors:
                content = soup.select_one(selector)
                if content:
                    content_text = content.get_text(separator='\n', strip=True)
                    break
            
            # Fallback to body if no specific content found
            if not content_text:
                body = soup.find('body')
                if body:
                    content_text = body.get_text(separator='\n', strip=True)
            
            # Clean up text
            content_text = re.sub(r'\n\s*\n', '\n\n', content_text)
            content_text = re.sub(r' +', ' ', content_text)
            
            return {
                'title': title_text,
                'content': content_text,
                'url': url
            }
            
        except Exception as e:
            logger.error(f"Error extracting content from URL {url}: {str(e)}")
            raise
    
    async def extract_youtube_transcript(self, youtube_url: str) -> Dict[str, Any]:
        """Extract transcript from YouTube video"""
        try:
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': '%(id)s.%(ext)s',
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract video info
                info = ydl.extract_info(youtube_url, download=False)
                
                video_title = info.get('title', 'Unknown Title')
                video_duration = info.get('duration', 0)
                video_id = info.get('id', '')
                
                # Try to get automatic captions first
                automatic_captions = info.get('automatic_captions', {})
                subtitles = info.get('subtitles', {})
                
                transcript_text = ""
                
                # Try English captions first
                for lang in ['en', 'en-US', 'en-GB']:
                    if lang in automatic_captions:
                        captions = automatic_captions[lang]
                        for caption in captions:
                            if caption.get('ext') == 'vtt':
                                caption_url = caption.get('url')
                                if caption_url:
                                    transcript_text = await self._download_vtt_captions(caption_url)
                                    break
                        if transcript_text:
                            break
                    
                    if lang in subtitles:
                        captions = subtitles[lang]
                        for caption in captions:
                            if caption.get('ext') == 'vtt':
                                caption_url = caption.get('url')
                                if caption_url:
                                    transcript_text = await self._download_vtt_captions(caption_url)
                                    break
                        if transcript_text:
                            break
                
                # If no captions found, we'll need to download audio and transcribe
                if not transcript_text:
                    logger.info("No captions found, will need audio transcription")
                    # This would require downloading audio and using Whisper
                    # For now, return empty transcript with metadata
                    transcript_text = "No captions available for this video."
                
                return {
                    'title': video_title,
                    'transcript': transcript_text,
                    'duration': video_duration,
                    'video_id': video_id,
                    'url': youtube_url
                }
                
        except Exception as e:
            logger.error(f"Error extracting YouTube transcript: {str(e)}")
            raise
    
    async def _download_vtt_captions(self, caption_url: str) -> str:
        """Download and parse VTT captions"""
        try:
            response = requests.get(caption_url, timeout=30)
            response.raise_for_status()
            
            vtt_content = response.text
            
            # Parse VTT content to extract text
            lines = vtt_content.split('\n')
            transcript_lines = []
            
            for line in lines:
                line = line.strip()
                # Skip VTT headers, timestamps, and empty lines
                if (line and 
                    not line.startswith('WEBVTT') and 
                    not line.startswith('NOTE') and 
                    not '-->' in line and 
                    not line.isdigit()):
                    
                    # Remove HTML tags
                    clean_line = re.sub(r'<[^>]+>', '', line)
                    if clean_line:
                        transcript_lines.append(clean_line)
            
            return ' '.join(transcript_lines)
            
        except Exception as e:
            logger.error(f"Error downloading VTT captions: {str(e)}")
            return ""
    
    def calculate_reading_time(self, text: str, wpm: int = 200) -> int:
        """Calculate estimated reading time in minutes"""
        word_count = len(text.split())
        reading_time = max(1, round(word_count / wpm))
        return reading_time
    
    def calculate_compression_ratio(self, original_text: str, summary_text: str) -> float:
        """Calculate compression ratio between original and summary"""
        original_words = len(original_text.split())
        summary_words = len(summary_text.split())
        
        if original_words == 0:
            return 0.0
        
        ratio = (original_words - summary_words) / original_words * 100
        return round(ratio, 2)
    
    def is_valid_url(self, url: str) -> bool:
        """Validate if string is a valid URL"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    def is_youtube_url(self, url: str) -> bool:
        """Check if URL is a YouTube video"""
        youtube_patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)',
            r'youtube\.com\/.*[?&]v=',
        ]
        
        for pattern in youtube_patterns:
            if re.search(pattern, url, re.IGNORECASE):
                return True
        return False

# Global content processor instance
content_processor = ContentProcessor()
