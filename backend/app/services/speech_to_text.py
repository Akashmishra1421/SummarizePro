"""
Speech-to-Text Service (OpenAI Whisper)
Handles YouTube video transcription and audio processing
"""

import logging
import yt_dlp
import tempfile
import os
import asyncio
import subprocess
import re
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class SpeechToTextService:
    """Handles YouTube transcription using Whisper"""
    
    def __init__(self):
        self.whisper_model = None
        self.transcript_cache = {}  # Simple in-memory cache: video_id -> transcript_data
        self.max_cache_size = 50  # Limit cache to 50 videos
    
    def is_youtube_url(self, url: str) -> bool:
        """Validate YouTube URL"""
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/)',
            r'youtube\.com\/.*[?&]v='
        ]
        return any(re.search(p, url, re.IGNORECASE) for p in patterns)
    
    async def extract_transcript(self, youtube_url: str) -> Dict[str, Any]:
        """Extract transcript from YouTube video with caching"""
        try:
            # Get video info first to extract video ID
            video_info = await self._get_video_info(youtube_url)
            video_id = video_info['id']
            
            # Check cache first
            if video_id in self.transcript_cache:
                logger.info(f"✓ Using cached transcript for video {video_id}")
                return self.transcript_cache[video_id]
            
            # Try to get captions first
            transcript = await self._get_captions(video_info)
            
            # If no captions, transcribe audio with Whisper
            if not transcript:
                logger.info("No captions found, using Whisper transcription")
                transcript = await self._transcribe_audio(youtube_url, video_id)
            
            result = {
                'title': video_info['title'],
                'transcript': transcript,
                'duration': video_info['duration'],
                'video_id': video_id,
                'url': youtube_url,
                'word_count': len(transcript.split())
            }
            
            # Cache the result (with size limit)
            if len(self.transcript_cache) >= self.max_cache_size:
                # Remove oldest entry (FIFO)
                oldest_key = next(iter(self.transcript_cache))
                del self.transcript_cache[oldest_key]
            self.transcript_cache[video_id] = result
            
            return result
        except Exception as e:
            logger.error(f"Error extracting YouTube transcript: {str(e)}")
            raise
    
    async def _get_video_info(self, url: str) -> Dict[str, Any]:
        """Get YouTube video metadata"""
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'nocheckcertificate': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android'],
                    'skip': ['dash', 'hls'],
                }
            },
            'http_headers': {
                'User-Agent': 'com.google.android.youtube/17.36.4 (Linux; U; Android 12; GB) gzip',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            },
        }
        
        loop = asyncio.get_event_loop()
        info = await loop.run_in_executor(
            None,
            lambda: yt_dlp.YoutubeDL(ydl_opts).extract_info(url, download=False)
        )
        
        return {
            'title': info.get('title', 'Unknown'),
            'duration': info.get('duration', 0),
            'id': info.get('id', ''),
            'captions': info.get('automatic_captions', {}),
            'subtitles': info.get('subtitles', {})
        }
    
    async def _get_captions(self, video_info: Dict[str, Any]) -> Optional[str]:
        """Try to get automatic captions with aggressive fallback to avoid Whisper"""
        # Try multiple languages - prioritize English variants, then any language
        languages = ['en', 'en-US', 'en-GB', 'en-IN', 'en-AU', 'en-CA']

        # First pass: Try English automatic captions (most common)
        for lang in languages:
            if lang in video_info['captions']:
                for caption in video_info['captions'][lang]:
                    if caption.get('ext') in ['vtt', 'json3', 'srv1', 'srv2', 'srv3']:
                        transcript = await self._download_vtt(caption['url'])
                        if transcript and len(transcript.split()) > 10:  # Lower threshold
                            logger.info(f"✓ Retrieved automatic captions in {lang} ({len(transcript.split())} words)")
                            return transcript

        # Second pass: Try English manual subtitles
        for lang in languages:
            if lang in video_info['subtitles']:
                for subtitle in video_info['subtitles'][lang]:
                    if subtitle.get('ext') in ['vtt', 'json3', 'srv1', 'srv2', 'srv3']:
                        transcript = await self._download_vtt(subtitle['url'])
                        if transcript and len(transcript.split()) > 10:
                            logger.info(f"✓ Retrieved manual subtitles in {lang} ({len(transcript.split())} words)")
                            return transcript

        # Third pass: Try ALL available automatic captions in any language
        logger.info("No English captions found, trying all available languages")
        for lang in video_info['captions'].keys():
            for caption in video_info['captions'][lang]:
                if caption.get('ext') in ['vtt', 'json3', 'srv1', 'srv2', 'srv3']:
                    transcript = await self._download_vtt(caption['url'])
                    if transcript and len(transcript.split()) > 10:
                        logger.info(f"✓ Retrieved captions in {lang} ({len(transcript.split())} words)")
                        return transcript

        # Fourth pass: Try ALL available manual subtitles
        for lang in video_info['subtitles'].keys():
            for subtitle in video_info['subtitles'][lang]:
                if subtitle.get('ext') in ['vtt', 'json3', 'srv1', 'srv2', 'srv3']:
                    transcript = await self._download_vtt(subtitle['url'])
                    if transcript and len(transcript.split()) > 10:
                        logger.info(f"✓ Retrieved subtitles in {lang} ({len(transcript.split())} words)")
                        return transcript

        logger.warning("⚠ No captions found in any language - will use Whisper (slow)")
        return None
    
    async def _download_vtt(self, url: str) -> str:
        """Download and parse VTT/JSON captions with improved parsing"""
        try:
            import requests
            import json
            
            response = requests.get(url, timeout=15)  # Reduced timeout
            response.raise_for_status()
            
            # Check if it's JSON format (YouTube's json3 format)
            if 'json' in url.lower() or url.endswith('json3'):
                try:
                    data = json.loads(response.text)
                    # Extract text from JSON events
                    transcript_lines = []
                    if 'events' in data:
                        for event in data['events']:
                            if 'segs' in event:
                                for seg in event['segs']:
                                    if 'utf8' in seg:
                                        transcript_lines.append(seg['utf8'])
                    transcript = ' '.join(transcript_lines)
                    if transcript:
                        logger.info(f"Parsed JSON transcript: {len(transcript.split())} words")
                        return transcript
                except:
                    pass  # Fall through to VTT parsing

            # Parse VTT format
            lines = response.text.split('\n')
            transcript_lines = []
            in_note = False
            seen_lines = set()  # Deduplicate repeated captions

            for line in lines:
                line = line.strip()

                # Skip header and metadata
                if line.startswith('WEBVTT') or line.startswith('Kind:') or line.startswith('Language:'):
                    continue
                if line.startswith('NOTE'):
                    in_note = True
                    continue
                if in_note:
                    if not line:
                        in_note = False
                    continue

                # Skip timestamp lines and cue identifiers
                if '-->' in line or line.isdigit():
                    continue

                # Skip empty lines
                if not line:
                    continue

                # Remove HTML tags, styling, and voice tags
                clean_line = re.sub(r'<[^>]+>', '', line)
                clean_line = re.sub(r'\[.*?\]', '', clean_line)  # Remove [Music], [Applause], etc.
                clean_line = clean_line.strip()

                # Deduplicate and add
                if clean_line and clean_line not in seen_lines:
                    seen_lines.add(clean_line)
                    transcript_lines.append(clean_line)

            transcript = ' '.join(transcript_lines)
            if transcript:
                logger.info(f"Parsed VTT transcript: {len(transcript.split())} words")
            return transcript
        except Exception as e:
            logger.debug(f"Error downloading captions from {url[:50]}...: {str(e)}")
            return ""
    
    async def _transcribe_audio(self, url: str, video_id: str) -> str:
        """Transcribe audio using OpenAI Whisper"""
        # Check FFmpeg availability
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("FFmpeg not found. Please install FFmpeg.")
            raise RuntimeError(
                "FFmpeg is required for audio transcription but is not installed. "
                "Please install it:\n"
                "Windows: choco install ffmpeg (or winget install ffmpeg)\n"
                "Linux: sudo apt install ffmpeg\n"
                "Mac: brew install ffmpeg\n"
                "Download: https://ffmpeg.org/download.html"
            )
        
        audio_file = None
        try:
            # Download audio
            temp_dir = tempfile.mkdtemp()
            audio_file = os.path.join(temp_dir, video_id)  # No extension, let yt-dlp add it
            
            ydl_opts = {
                'format': 'bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best',
                'outtmpl': audio_file,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '128',
                }],
                'quiet': False,
                'no_warnings': False,
                'nocheckcertificate': True,
                'geo_bypass': True,
                'age_limit': None,
                'extractor_args': {
                    'youtube': {
                        'player_client': ['android', 'web'],
                        'skip': ['hls'],
                    }
                },
                'http_headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-us,en;q=0.5',
                },
            }
            
            logger.info(f"Downloading audio for {video_id}")
            loop = asyncio.get_event_loop()
            
            # Try downloading with retry logic
            download_success = False
            last_error = None
            
            # Try with simplified approach first
            try:
                logger.info("Attempting audio download...")
                await loop.run_in_executor(
                    None,
                    lambda: yt_dlp.YoutubeDL(ydl_opts).download([url])
                )
                
                # Check for the downloaded file with various extensions
                # yt-dlp adds .mp3 extension after FFmpeg processing
                for ext in ['.mp3', '.m4a', '.webm', '.opus', '']:
                    test_file = audio_file + ext
                    if os.path.exists(test_file):
                        audio_file = test_file
                        download_success = True
                        logger.info(f"Audio file found: {test_file}")
                        break
                
                if not download_success:
                    logger.warning(f"Audio file not found. Checked: {audio_file}.*")
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Download failed: {last_error}")
            
            if not download_success:
                raise RuntimeError(f"Audio download failed. Error: {last_error}")
            
            # Transcribe with Whisper
            logger.info("Transcribing with Whisper")
            whisper_model = self._get_whisper_model()
            
            result = await loop.run_in_executor(
                None,
                lambda: whisper_model(audio_file)
            )
            
            return result.get('text', '')
        
        finally:
            # Cleanup
            if audio_file and os.path.exists(audio_file):
                try:
                    os.unlink(audio_file)
                    temp_dir = os.path.dirname(audio_file)
                    if os.path.exists(temp_dir) and not os.listdir(temp_dir):
                        os.rmdir(temp_dir)
                except Exception as e:
                    logger.warning(f"Cleanup failed: {str(e)}")
    
    def _get_whisper_model(self):
        """Lazy load OpenAI Whisper model for speech-to-text"""
        if self.whisper_model is None:
            try:
                from transformers import pipeline
                import torch
                
                logger.info("Loading OpenAI Whisper model for speech-to-text...")
                device = 0 if torch.cuda.is_available() else -1
                torch_dtype = torch.float16 if torch.cuda.is_available() else torch.float32
                
                self.whisper_model = pipeline(
                    "automatic-speech-recognition",
                    model="openai/whisper-base",
                    device=device,
                    torch_dtype=torch_dtype,
                    chunk_length_s=30,  # Process in 30-second chunks
                    return_timestamps=False
                )
                logger.info("✓ OpenAI Whisper model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {str(e)}")
                raise
        
        return self.whisper_model

# Global instance
speech_to_text = SpeechToTextService()
