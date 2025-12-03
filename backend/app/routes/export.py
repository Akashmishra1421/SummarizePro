"""
Export API Routes
Handles document export and text-to-speech functionality
"""

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from pydantic import BaseModel
from typing import Optional, Dict, Any
import logging
import tempfile
import os
from pathlib import Path
import io

# Document generation imports
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from docx import Document
from docx.shared import Inches

# Text-to-speech imports
from gtts import gTTS
import pyttsx3

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models
class ExportRequest(BaseModel):
    content: str
    title: Optional[str] = "Summary Report"
    format: str  # txt, docx, pdf
    metadata: Optional[Dict[str, Any]] = {}

class TTSRequest(BaseModel):
    text: str
    language: Optional[str] = "en"
    speed: Optional[float] = 1.0

@router.post("/export/txt")
async def export_txt(request: ExportRequest):
    """Export content as TXT file"""
    try:
        logger.info("Exporting content as TXT")
        
        if not request.content.strip():
            raise HTTPException(status_code=400, detail="Content cannot be empty")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as temp_file:
            # Write only the content
            temp_file.write(request.content)
            temp_file_path = temp_file.name
        
        # Return file
        filename = f"{request.title.replace(' ', '_')}.txt"
        return FileResponse(
            path=temp_file_path,
            filename=filename,
            media_type='text/plain',
            background=BackgroundTask(os.unlink, temp_file_path)  # Clean up after sending
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting TXT: {str(e)}")
        raise HTTPException(status_code=500, detail=f"TXT export failed: {str(e)}")

@router.post("/export/docx")
async def export_docx(request: ExportRequest):
    """Export content as DOCX file"""
    try:
        logger.info("Exporting content as DOCX")
        
        if not request.content.strip():
            raise HTTPException(status_code=400, detail="Content cannot be empty")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as temp_file:
            temp_file_path = temp_file.name
        
        # Create DOCX document
        doc = Document()
        
        # Add content directly without any headers or metadata
        # Split content into paragraphs and add them
        paragraphs = request.content.split('\n\n')
        for paragraph in paragraphs:
            if paragraph.strip():
                doc.add_paragraph(paragraph.strip())
        
        # Save document
        doc.save(temp_file_path)
        
        # Return file
        filename = f"{request.title.replace(' ', '_')}.docx"
        return FileResponse(
            path=temp_file_path,
            filename=filename,
            media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            background=BackgroundTask(os.unlink, temp_file_path)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting DOCX: {str(e)}")
        raise HTTPException(status_code=500, detail=f"DOCX export failed: {str(e)}")

@router.post("/export/pdf")
async def export_pdf(request: ExportRequest):
    """Export content as PDF file"""
    try:
        logger.info("Exporting content as PDF")
        
        if not request.content.strip():
            raise HTTPException(status_code=400, detail="Content cannot be empty")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_file_path = temp_file.name
        
        # Create PDF document with smaller margins for more content space
        doc = SimpleDocTemplate(
            temp_file_path,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        
        # Get styles
        styles = getSampleStyleSheet()
        
        # Create a clean, simple style for the content
        content_style = ParagraphStyle(
            'ContentStyle',
            parent=styles['Normal'],
            fontSize=11,
            leading=14,
            spaceAfter=6
        )
        
        # Build document content - just the summary, no metadata or headers
        content = []
        
        # Add main content directly
        for paragraph in request.content.split('\n\n'):
            if paragraph.strip():
                content.append(Paragraph(paragraph.strip(), content_style))
                content.append(Spacer(1, 8))
        
        # Build PDF
        doc.build(content)
        
        # Return file
        filename = f"{request.title.replace(' ', '_')}.pdf"
        return FileResponse(
            path=temp_file_path,
            filename=filename,
            media_type='application/pdf',
            background=BackgroundTask(os.unlink, temp_file_path)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"PDF export failed: {str(e)}")

@router.post("/tts/generate")
async def generate_tts(request: TTSRequest):
    """Generate text-to-speech audio file"""
    try:
        logger.info("Generating TTS audio")
        
        if not request.text.strip():
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(request.text) > 5000:
            raise HTTPException(status_code=400, detail="Text too long for TTS (max 5000 characters)")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
            temp_file_path = temp_file.name
        
        try:
            # Use gTTS for text-to-speech
            tts = gTTS(
                text=request.text,
                lang=request.language,
                slow=False if request.speed >= 1.0 else True
            )
            
            # Save synchronously to avoid async issues
            tts.save(temp_file_path)
            
            # Verify file was created
            if not os.path.exists(temp_file_path) or os.path.getsize(temp_file_path) == 0:
                raise Exception("TTS file generation failed")
            
            # Return audio file
            return FileResponse(
                path=temp_file_path,
                filename="summary_audio.mp3",
                media_type='audio/mpeg',
                background=BackgroundTask(os.unlink, temp_file_path)
            )
            
        except Exception as gtts_error:
            logger.warning(f"gTTS failed: {str(gtts_error)}, trying pyttsx3")
            
            # Fallback to pyttsx3
            try:
                engine = pyttsx3.init()
                
                # Set properties
                rate = engine.getProperty('rate')
                engine.setProperty('rate', int(rate * request.speed))
                
                # Save to file
                engine.save_to_file(request.text, temp_file_path.replace('.mp3', '.wav'))
                engine.runAndWait()
                
                wav_path = temp_file_path.replace('.mp3', '.wav')

                return FileResponse(
                    path=wav_path,
                    filename="summary_audio.wav",
                    media_type='audio/wav',
                    background=BackgroundTask(os.unlink, wav_path)
                )
                
            except Exception as pyttsx3_error:
                logger.error(f"Both TTS engines failed: gTTS: {gtts_error}, pyttsx3: {pyttsx3_error}")
                raise HTTPException(status_code=500, detail="TTS generation failed with both engines")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating TTS: {str(e)}")
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

@router.get("/tts/languages")
async def get_supported_languages():
    """Get list of supported TTS languages"""
    try:
        # Common gTTS supported languages
        supported_languages = {
            'en': 'English',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'it': 'Italian',
            'pt': 'Portuguese',
            'ru': 'Russian',
            'ja': 'Japanese',
            'ko': 'Korean',
            'zh': 'Chinese (Mandarin)',
            'ar': 'Arabic',
            'hi': 'Hindi',
            'nl': 'Dutch',
            'sv': 'Swedish',
            'no': 'Norwegian',
            'da': 'Danish',
            'fi': 'Finnish',
            'pl': 'Polish',
            'tr': 'Turkish',
            'th': 'Thai'
        }
        
        return {
            'supported_languages': supported_languages,
            'default_language': 'en',
            'total_languages': len(supported_languages)
        }
        
    except Exception as e:
        logger.error(f"Error getting supported languages: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get supported languages")

@router.post("/export/batch")
async def batch_export(
    content: str,
    title: str = "Summary Report",
    formats: list = ["txt", "docx", "pdf"],
    metadata: dict = {}
):
    """Export content in multiple formats"""
    try:
        logger.info(f"Batch exporting content in formats: {formats}")
        
        if not content.strip():
            raise HTTPException(status_code=400, detail="Content cannot be empty")
        
        valid_formats = {"txt", "docx", "pdf"}
        invalid_formats = set(formats) - valid_formats
        
        if invalid_formats:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid formats: {invalid_formats}. Supported: {valid_formats}"
            )
        
        results = {}
        
        for format_type in formats:
            try:
                request = ExportRequest(
                    content=content,
                    title=title,
                    format=format_type,
                    metadata=metadata
                )
                
                if format_type == "txt":
                    result = await export_txt(request)
                elif format_type == "docx":
                    result = await export_docx(request)
                elif format_type == "pdf":
                    result = await export_pdf(request)
                
                results[format_type] = {
                    'status': 'success',
                    'filename': result.filename if hasattr(result, 'filename') else f"{title}.{format_type}"
                }
                
            except Exception as e:
                logger.error(f"Failed to export {format_type}: {str(e)}")
                results[format_type] = {
                    'status': 'error',
                    'error': str(e)
                }
        
        return {
            'results': results,
            'total_formats': len(formats),
            'successful_exports': len([r for r in results.values() if r['status'] == 'success']),
            'failed_exports': len([r for r in results.values() if r['status'] == 'error'])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch export: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch export failed: {str(e)}")
