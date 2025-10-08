"""
Summarization API Routes
Handles all summarization endpoints for different content types
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Dict, Any
import logging
import tempfile
import os
import asyncio
from pathlib import Path

from services.model_manager_simple import model_manager
from services.content_processor import content_processor

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models for request/response
class TextSummarizeRequest(BaseModel):
    text: str
    max_length: Optional[int] = 150
    min_length: Optional[int] = 50
    summary_type: Optional[str] = "comprehensive"  # comprehensive, bullet_points, story

class URLSummarizeRequest(BaseModel):
    url: HttpUrl
    max_length: Optional[int] = 150
    min_length: Optional[int] = 50
    summary_type: Optional[str] = "comprehensive"

class YoutubeSummarizeRequest(BaseModel):
    url: HttpUrl
    max_length: Optional[int] = 200
    min_length: Optional[int] = 100
    summary_type: Optional[str] = "comprehensive"

class SummaryResponse(BaseModel):
    summary: str
    keywords: List[str]
    topics: List[Dict[str, Any]]
    sentiment: Dict[str, Any]
    metadata: Dict[str, Any]

@router.post("/summarize/text", response_model=SummaryResponse)
async def summarize_text(request: TextSummarizeRequest):
    """Summarize plain text input using FLAN-T5-XL"""
    try:
        logger.info("Processing text summarization request")
        
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text content cannot be empty")
        
        if len(request.text.split()) < 10:
            raise HTTPException(status_code=400, detail="Text too short for summarization (minimum 10 words)")
        
        # Get models
        summarizer = model_manager.get_text_summarizer()
        keybert = model_manager.get_keybert_model()
        bertopic = model_manager.get_bertopic_model()
        sentiment_analyzer = model_manager.get_sentiment_model()
        
        # Generate summary based on type
        if request.summary_type == "bullet_points":
            prompt = f"Summarize the following text in bullet points:\n\n{request.text}"
        elif request.summary_type == "story":
            prompt = f"Rewrite the following text as a coherent story:\n\n{request.text}"
        else:  # comprehensive
            prompt = f"Provide a comprehensive summary of the following text:\n\n{request.text}"
        
        # Generate summary
        summary_result = summarizer(
            prompt,
            max_length=request.max_length,
            min_length=request.min_length,
            do_sample=False,
            temperature=0.7
        )
        
        summary_text = summary_result[0]['generated_text'] if summary_result else "Failed to generate summary"
        
        # Extract keywords
        keywords = keybert.extract_keywords(
            request.text, 
            keyphrase_ngram_range=(1, 2), 
            stop_words='english',
            top_k=10
        )
        keyword_list = [kw[0] for kw in keywords]
        
        # Extract topics
        try:
            topics, _ = bertopic.fit_transform([request.text])
            topic_info = bertopic.get_topic_info()
            topic_list = []
            for _, row in topic_info.head(5).iterrows():
                if row['Topic'] != -1:  # Skip outlier topic
                    topic_list.append({
                        'topic_id': int(row['Topic']),
                        'count': int(row['Count']),
                        'name': row['Name'] if 'Name' in row else f"Topic {row['Topic']}"
                    })
        except Exception as e:
            logger.warning(f"Topic extraction failed: {str(e)}")
            topic_list = []
        
        # Analyze sentiment
        sentiment_text = request.text[:400]  # Safe limit for sentiment analysis
        try:
            sentiment_result = sentiment_analyzer(sentiment_text)
            sentiment_data = {
                'label': sentiment_result[0]['label'],
                'score': round(sentiment_result[0]['score'], 3)
            }
        except Exception as e:
            logger.warning(f"Sentiment analysis failed: {str(e)}")
            sentiment_data = {
                'label': 'NEUTRAL',
                'score': 0.5
            }
        
        # Calculate metadata
        original_words = len(request.text.split())
        summary_words = len(summary_text.split())
        compression_ratio = content_processor.calculate_compression_ratio(request.text, summary_text)
        reading_time = content_processor.calculate_reading_time(summary_text)
        
        metadata = {
            'original_word_count': original_words,
            'summary_word_count': summary_words,
            'compression_ratio': compression_ratio,
            'reading_time_minutes': reading_time,
            'content_type': 'text',
            'summary_type': request.summary_type
        }
        
        return SummaryResponse(
            summary=summary_text,
            keywords=keyword_list,
            topics=topic_list,
            sentiment=sentiment_data,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in text summarization: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")

@router.post("/summarize/document", response_model=SummaryResponse)
async def summarize_document(
    files: List[UploadFile] = File(...),
    max_length: int = Form(150),
    min_length: int = Form(50),
    summary_type: str = Form("comprehensive")
):
    """Summarize document files (PDF, DOCX, TXT) using BART-Large-CNN"""
    try:
        logger.info(f"Processing document summarization for {len(files)} files")
        
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        
        # Process all files and combine text
        combined_text = ""
        processed_files = []
        
        for file in files:
            if not file.filename:
                continue
                
            # Check file extension
            file_extension = Path(file.filename).suffix.lower()
            if file_extension not in content_processor.supported_extensions:
                raise HTTPException(
                    status_code=400, 
                    detail=f"Unsupported file type: {file_extension}. Supported: {', '.join(content_processor.supported_extensions)}"
                )
            
            # Save file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
                content = await file.read()
                temp_file.write(content)
                temp_file_path = temp_file.name
            
            try:
                # Extract text from file
                file_type = file_extension[1:]  # Remove dot
                extracted_text = await content_processor.extract_text_from_file(temp_file_path, file_type)
                
                if extracted_text.strip():
                    combined_text += f"\n\n--- Content from {file.filename} ---\n\n{extracted_text}"
                    processed_files.append(file.filename)
                
            finally:
                # Clean up temp file
                os.unlink(temp_file_path)
        
        if not combined_text.strip():
            raise HTTPException(status_code=400, detail="No text content extracted from files")
        
        if len(combined_text.split()) < 10:
            raise HTTPException(status_code=400, detail="Extracted text too short for summarization")
        
        # Get models
        summarizer = model_manager.get_document_summarizer()
        keybert = model_manager.get_keybert_model()
        bertopic = model_manager.get_bertopic_model()
        sentiment_analyzer = model_manager.get_sentiment_model()
        
        # Split text into chunks if too long for model
        max_chunk_size = 800  # Conservative chunk size for BART (1024 tokens max)
        text_chunks = []
        words = combined_text.split()
        
        # Create smaller, overlapping chunks
        for i in range(0, len(words), max_chunk_size):
            chunk = ' '.join(words[i:i + max_chunk_size])
            # Only add non-empty chunks with sufficient content
            if len(chunk.split()) >= 10:  # Minimum 10 words per chunk
                text_chunks.append(chunk)
        
        # Summarize each chunk
        chunk_summaries = []
        for i, chunk in enumerate(text_chunks):
            try:
                # Ensure chunk is not too long
                chunk_words = chunk.split()
                if len(chunk_words) > 800:
                    chunk = ' '.join(chunk_words[:800])
                
                summary_result = summarizer(
                    chunk,
                    max_length=min(max_length, len(chunk.split()) // 2),  # Adaptive max length
                    min_length=min(min_length, 20),
                    do_sample=False,
                    truncation=True
                )
                if summary_result and len(summary_result) > 0:
                    chunk_summaries.append(summary_result[0]['summary_text'])
                else:
                    logger.warning(f"Empty summary result for chunk {i}")
            except Exception as e:
                logger.warning(f"Failed to summarize chunk {i}: {str(e)}")
                # Add a fallback summary
                chunk_summaries.append(f"Summary of section {i+1}: {chunk[:100]}...")
                continue
        
        # Combine chunk summaries
        if len(chunk_summaries) > 1:
            # Summarize the summaries for final result
            combined_summary = ' '.join(chunk_summaries)
            final_summary_result = summarizer(
                combined_summary,
                max_length=max_length,
                min_length=min_length,
                do_sample=False
            )
            final_summary = final_summary_result[0]['summary_text']
        else:
            final_summary = chunk_summaries[0] if chunk_summaries else "Failed to generate summary"
        
        # Extract keywords from combined text
        keywords = keybert.extract_keywords(
            combined_text[:5000],  # Limit for performance
            keyphrase_ngram_range=(1, 2),
            stop_words='english',
            top_k=10
        )
        keyword_list = [kw[0] for kw in keywords]
        
        # Extract topics
        try:
            topics, _ = bertopic.fit_transform([combined_text[:5000]])
            topic_info = bertopic.get_topic_info()
            topic_list = []
            for _, row in topic_info.head(5).iterrows():
                if row['Topic'] != -1:
                    topic_list.append({
                        'topic_id': int(row['Topic']),
                        'count': int(row['Count']),
                        'name': row['Name'] if 'Name' in row else f"Topic {row['Topic']}"
                    })
        except Exception as e:
            logger.warning(f"Topic extraction failed: {str(e)}")
            topic_list = []
        
        # Analyze sentiment (truncate to model's max length)
        sentiment_text = combined_text[:400]  # Safe limit for sentiment analysis
        try:
            sentiment_result = sentiment_analyzer(sentiment_text)
            sentiment_data = {
                'label': sentiment_result[0]['label'],
                'score': round(sentiment_result[0]['score'], 3)
            }
        except Exception as e:
            logger.warning(f"Sentiment analysis failed: {str(e)}")
            sentiment_data = {
                'label': 'NEUTRAL',
                'score': 0.5
            }
        
        # Calculate metadata
        original_words = len(combined_text.split())
        summary_words = len(final_summary.split())
        compression_ratio = content_processor.calculate_compression_ratio(combined_text, final_summary)
        reading_time = content_processor.calculate_reading_time(final_summary)
        
        metadata = {
            'original_word_count': original_words,
            'summary_word_count': summary_words,
            'compression_ratio': compression_ratio,
            'reading_time_minutes': reading_time,
            'content_type': 'document',
            'summary_type': summary_type,
            'processed_files': processed_files,
            'file_count': len(processed_files)
        }
        
        return SummaryResponse(
            summary=final_summary,
            keywords=keyword_list,
            topics=topic_list,
            sentiment=sentiment_data,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in document summarization: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Document summarization failed: {str(e)}")

@router.post("/summarize/url", response_model=SummaryResponse)
async def summarize_url(request: URLSummarizeRequest):
    """Summarize web article content using Pegasus-XSUM"""
    try:
        logger.info(f"Processing URL summarization for: {request.url}")
        
        # Extract content from URL
        url_content = await content_processor.extract_from_url(str(request.url))
        
        if not url_content['content'].strip():
            raise HTTPException(status_code=400, detail="No content extracted from URL")
        
        if len(url_content['content'].split()) < 10:
            raise HTTPException(status_code=400, detail="URL content too short for summarization")
        
        # Get models
        summarizer = model_manager.get_url_summarizer()
        keybert = model_manager.get_keybert_model()
        bertopic = model_manager.get_bertopic_model()
        sentiment_analyzer = model_manager.get_sentiment_model()
        
        # Summarize content
        content_text = url_content['content'][:1024]  # Limit for Pegasus
        
        summary_result = summarizer(
            content_text,
            max_length=request.max_length,
            min_length=request.min_length,
            do_sample=False
        )
        
        summary_text = summary_result[0]['summary_text'] if summary_result else "Failed to generate summary"
        
        # Extract keywords
        keywords = keybert.extract_keywords(
            url_content['content'][:5000],
            keyphrase_ngram_range=(1, 2),
            stop_words='english',
            top_k=10
        )
        keyword_list = [kw[0] for kw in keywords]
        
        # Extract topics
        try:
            topics, _ = bertopic.fit_transform([url_content['content'][:5000]])
            topic_info = bertopic.get_topic_info()
            topic_list = []
            for _, row in topic_info.head(5).iterrows():
                if row['Topic'] != -1:
                    topic_list.append({
                        'topic_id': int(row['Topic']),
                        'count': int(row['Count']),
                        'name': row['Name'] if 'Name' in row else f"Topic {row['Topic']}"
                    })
        except Exception as e:
            logger.warning(f"Topic extraction failed: {str(e)}")
            topic_list = []
        
        # Analyze sentiment
        sentiment_result = sentiment_analyzer(url_content['content'][:512])
        sentiment_data = {
            'label': sentiment_result[0]['label'],
            'score': round(sentiment_result[0]['score'], 3)
        }
        
        # Calculate metadata
        original_words = len(url_content['content'].split())
        summary_words = len(summary_text.split())
        compression_ratio = content_processor.calculate_compression_ratio(url_content['content'], summary_text)
        reading_time = content_processor.calculate_reading_time(summary_text)
        
        metadata = {
            'original_word_count': original_words,
            'summary_word_count': summary_words,
            'compression_ratio': compression_ratio,
            'reading_time_minutes': reading_time,
            'content_type': 'url',
            'summary_type': request.summary_type,
            'source_url': str(request.url),
            'source_title': url_content['title']
        }
        
        return SummaryResponse(
            summary=summary_text,
            keywords=keyword_list,
            topics=topic_list,
            sentiment=sentiment_data,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in URL summarization: {str(e)}")
        raise HTTPException(status_code=500, detail=f"URL summarization failed: {str(e)}")

@router.post("/summarize/youtube", response_model=SummaryResponse)
async def summarize_youtube(request: YoutubeSummarizeRequest):
    """Summarize YouTube video content using Whisper + Long-T5"""
    try:
        logger.info(f"Processing YouTube summarization for: {request.url}")
        
        # Validate YouTube URL
        if not content_processor.is_youtube_url(str(request.url)):
            raise HTTPException(status_code=400, detail="Invalid YouTube URL")
        
        # Extract transcript
        youtube_content = await content_processor.extract_youtube_transcript(str(request.url))
        
        if not youtube_content['transcript'].strip():
            raise HTTPException(status_code=400, detail="No transcript available for this video")
        
        if len(youtube_content['transcript'].split()) < 10:
            raise HTTPException(status_code=400, detail="Transcript too short for summarization")
        
        # Get models
        summarizer = model_manager.get_long_summarizer()
        keybert = model_manager.get_keybert_model()
        bertopic = model_manager.get_bertopic_model()
        sentiment_analyzer = model_manager.get_sentiment_model()
        
        # Prepare prompt for Long-T5
        prompt = f"Summarize the following video transcript: {youtube_content['transcript']}"
        
        # Summarize transcript
        summary_result = summarizer(
            prompt,
            max_length=request.max_length,
            min_length=request.min_length,
            do_sample=False,
            temperature=0.7
        )
        
        summary_text = summary_result[0]['generated_text'] if summary_result else "Failed to generate summary"
        
        # Extract keywords
        keywords = keybert.extract_keywords(
            youtube_content['transcript'][:5000],
            keyphrase_ngram_range=(1, 2),
            stop_words='english',
            top_k=10
        )
        keyword_list = [kw[0] for kw in keywords]
        
        # Extract topics
        try:
            topics, _ = bertopic.fit_transform([youtube_content['transcript'][:5000]])
            topic_info = bertopic.get_topic_info()
            topic_list = []
            for _, row in topic_info.head(5).iterrows():
                if row['Topic'] != -1:
                    topic_list.append({
                        'topic_id': int(row['Topic']),
                        'count': int(row['Count']),
                        'name': row['Name'] if 'Name' in row else f"Topic {row['Topic']}"
                    })
        except Exception as e:
            logger.warning(f"Topic extraction failed: {str(e)}")
            topic_list = []
        
        # Analyze sentiment
        sentiment_result = sentiment_analyzer(youtube_content['transcript'][:512])
        sentiment_data = {
            'label': sentiment_result[0]['label'],
            'score': round(sentiment_result[0]['score'], 3)
        }
        
        # Calculate metadata
        original_words = len(youtube_content['transcript'].split())
        summary_words = len(summary_text.split())
        compression_ratio = content_processor.calculate_compression_ratio(youtube_content['transcript'], summary_text)
        reading_time = content_processor.calculate_reading_time(summary_text)
        
        metadata = {
            'original_word_count': original_words,
            'summary_word_count': summary_words,
            'compression_ratio': compression_ratio,
            'reading_time_minutes': reading_time,
            'content_type': 'youtube',
            'summary_type': request.summary_type,
            'video_title': youtube_content['title'],
            'video_duration': youtube_content['duration'],
            'video_id': youtube_content['video_id'],
            'source_url': str(request.url)
        }
        
        return SummaryResponse(
            summary=summary_text,
            keywords=keyword_list,
            topics=topic_list,
            sentiment=sentiment_data,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in YouTube summarization: {str(e)}")
        raise HTTPException(status_code=500, detail=f"YouTube summarization failed: {str(e)}")

@router.post("/summarize/multilingual", response_model=SummaryResponse)
async def summarize_multilingual(request: TextSummarizeRequest):
    """Summarize multilingual text using mBART-Large-50"""
    try:
        logger.info("Processing multilingual text summarization")
        
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text content cannot be empty")
        
        # Get multilingual models
        summarizer = model_manager.get_multilingual_summarizer()
        keybert = model_manager.get_keybert_model()
        bertopic = model_manager.get_bertopic_model()
        sentiment_analyzer = model_manager.get_sentiment_model()
        
        # Generate summary
        summary_result = summarizer(
            request.text,
            max_length=request.max_length,
            min_length=request.min_length,
            do_sample=False
        )
        
        summary_text = summary_result[0]['generated_text'] if summary_result else "Failed to generate summary"
        
        # Extract keywords (works with multiple languages)
        keywords = keybert.extract_keywords(
            request.text,
            keyphrase_ngram_range=(1, 2),
            top_k=10
        )
        keyword_list = [kw[0] for kw in keywords]
        
        # Extract topics
        try:
            topics, _ = bertopic.fit_transform([request.text])
            topic_info = bertopic.get_topic_info()
            topic_list = []
            for _, row in topic_info.head(5).iterrows():
                if row['Topic'] != -1:
                    topic_list.append({
                        'topic_id': int(row['Topic']),
                        'count': int(row['Count']),
                        'name': row['Name'] if 'Name' in row else f"Topic {row['Topic']}"
                    })
        except Exception as e:
            logger.warning(f"Topic extraction failed: {str(e)}")
            topic_list = []
        
        # Analyze sentiment (multilingual model)
        sentiment_result = sentiment_analyzer(request.text[:512])
        sentiment_data = {
            'label': sentiment_result[0]['label'],
            'score': round(sentiment_result[0]['score'], 3)
        }
        
        # Calculate metadata
        original_words = len(request.text.split())
        summary_words = len(summary_text.split())
        compression_ratio = content_processor.calculate_compression_ratio(request.text, summary_text)
        reading_time = content_processor.calculate_reading_time(summary_text)
        
        metadata = {
            'original_word_count': original_words,
            'summary_word_count': summary_words,
            'compression_ratio': compression_ratio,
            'reading_time_minutes': reading_time,
            'content_type': 'multilingual_text',
            'summary_type': request.summary_type
        }
        
        return SummaryResponse(
            summary=summary_text,
            keywords=keyword_list,
            topics=topic_list,
            sentiment=sentiment_data,
            metadata=metadata
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in multilingual summarization: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Multilingual summarization failed: {str(e)}")
