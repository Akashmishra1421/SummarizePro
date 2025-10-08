"""
Model Manager for loading and caching ML models
Handles all the AI models used in Summarize-Pro
"""

import logging
import torch
from transformers import (
    AutoTokenizer, AutoModelForSeq2SeqLM, AutoModelForSequenceClassification,
    pipeline, WhisperProcessor, WhisperForConditionalGeneration
)
from sentence_transformers import SentenceTransformer
from keybert import KeyBERT
from bertopic import BERTopic
import os
from typing import Dict, Any, Optional
import gc

logger = logging.getLogger(__name__)

class ModelManager:
    """Manages loading and caching of ML models"""
    
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Using device: {self.device}")
        
    def get_text_summarizer(self):
        """Load FLAN-T5-XL for text summarization"""
        model_name = "google/flan-t5-xl"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "text2text-generation",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                # Fallback to smaller model
                fallback_model = "google/flan-t5-base"
                self.models[model_name] = pipeline(
                    "text2text-generation",
                    model=fallback_model,
                    device=0 if self.device == "cuda" else -1
                )
                logger.info(f"Loaded fallback model: {fallback_model}")
        
        return self.models[model_name]
    
    def get_document_summarizer(self):
        """Load BART-Large-CNN for document summarization"""
        model_name = "facebook/bart-large-cnn"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "summarization",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_url_summarizer(self):
        """Load Pegasus-XSUM for URL summarization"""
        model_name = "google/pegasus-xsum"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "summarization",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_long_summarizer(self):
        """Load Long-T5 for YouTube transcripts"""
        model_name = "google/long-t5-tglobal-base"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "text2text-generation",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_whisper_model(self):
        """Load Whisper for audio transcription"""
        model_name = "openai/whisper-base"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "automatic-speech-recognition",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_multilingual_summarizer(self):
        """Load mBART for multilingual summarization"""
        model_name = "facebook/mbart-large-50"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "text2text-generation",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_qa_model(self):
        """Load RoBERTa for Q&A"""
        model_name = "deepset/roberta-base-squad2"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "question-answering",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_multilingual_qa_model(self):
        """Load XLM-RoBERTa for multilingual Q&A"""
        model_name = "facebook/xlm-roberta-large-mlqa"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "question-answering",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_keybert_model(self):
        """Load KeyBERT for keyword extraction"""
        model_name = "keybert"
        if model_name not in self.models:
            try:
                logger.info("Loading KeyBERT...")
                self.models[model_name] = KeyBERT()
                logger.info("Successfully loaded KeyBERT")
            except Exception as e:
                logger.error(f"Failed to load KeyBERT: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_bertopic_model(self):
        """Load BERTopic for topic modeling"""
        model_name = "bertopic"
        if model_name not in self.models:
            try:
                logger.info("Loading BERTopic...")
                embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
                self.models[model_name] = BERTopic(embedding_model=embedding_model)
                logger.info("Successfully loaded BERTopic")
            except Exception as e:
                logger.error(f"Failed to load BERTopic: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_sentiment_model(self):
        """Load sentiment analysis model"""
        model_name = "nlptown/bert-base-multilingual-uncased-sentiment"
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "sentiment-analysis",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def clear_cache(self):
        """Clear model cache to free memory"""
        logger.info("Clearing model cache...")
        self.models.clear()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()
        logger.info("Model cache cleared")

# Global model manager instance
model_manager = ModelManager()
