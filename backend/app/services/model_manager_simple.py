"""
Simplified Model Manager for initial testing
Avoids problematic imports while keeping core functionality
"""

import logging
import torch
from transformers import pipeline
from typing import Dict, Any, Optional
import gc

logger = logging.getLogger(__name__)

class ModelManager:
    """Simplified model manager for testing"""
    
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Using device: {self.device}")
        
    def get_text_summarizer(self):
        """Load a smaller model for testing"""
        model_name = "facebook/bart-large-cnn"  # Using BART instead of FLAN-T5 for now
        if model_name not in self.models:
            try:
                logger.info(f"Loading {model_name}...")
                self.models[model_name] = pipeline(
                    "summarization",
                    model=model_name,
                    device=0 if self.device == "cuda" else -1,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    max_length=1024,  # Set explicit max length
                    truncation=True   # Enable truncation
                )
                logger.info(f"Successfully loaded {model_name}")
            except Exception as e:
                logger.error(f"Failed to load {model_name}: {str(e)}")
                raise
        
        return self.models[model_name]
    
    def get_document_summarizer(self):
        """Load BART-Large-CNN for document summarization"""
        return self.get_text_summarizer()  # Use same model for now
    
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
                # Fallback to BART
                logger.info("Falling back to BART model")
                return self.get_text_summarizer()
        
        return self.models[model_name]
    
    def get_long_summarizer(self):
        """Use BART for long content for now"""
        return self.get_text_summarizer()
    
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
        """Use BART for multilingual for now"""
        return self.get_text_summarizer()
    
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
        """Use same Q&A model for multilingual for now"""
        return self.get_qa_model()
    
    def get_keybert_model(self):
        """Simple keyword extraction without KeyBERT"""
        class SimpleKeywordExtractor:
            def extract_keywords(self, text, **kwargs):
                # Simple keyword extraction using word frequency
                import re
                from collections import Counter
                
                # Clean and tokenize text
                words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
                
                # Remove common stop words
                stop_words = {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those', 'a', 'an', 'as', 'if', 'then', 'than', 'so', 'very', 'just', 'now', 'only', 'also', 'even', 'well', 'back', 'still', 'way', 'get', 'make', 'go', 'know', 'take', 'see', 'come', 'think', 'say', 'want', 'use', 'find', 'give', 'tell', 'ask', 'work', 'seem', 'feel', 'try', 'leave', 'call'}
                
                filtered_words = [word for word in words if word not in stop_words and len(word) > 3]
                
                # Get most common words
                word_counts = Counter(filtered_words)
                top_k = kwargs.get('top_k', 10)
                
                # Return in KeyBERT format (word, score)
                return [(word, count/len(filtered_words)) for word, count in word_counts.most_common(top_k)]
        
        if 'keybert' not in self.models:
            self.models['keybert'] = SimpleKeywordExtractor()
        
        return self.models['keybert']
    
    def get_bertopic_model(self):
        """Simple topic modeling without BERTopic"""
        class SimpleTopicModel:
            def fit_transform(self, texts):
                # Simple topic extraction
                topics = [0] * len(texts)  # All texts assigned to topic 0
                return topics, None
            
            def get_topic_info(self):
                # Return simple topic info
                import pandas as pd
                return pd.DataFrame({
                    'Topic': [0],
                    'Count': [1],
                    'Name': ['General Topic']
                })
        
        if 'bertopic' not in self.models:
            self.models['bertopic'] = SimpleTopicModel()
        
        return self.models['bertopic']
    
    def get_sentiment_model(self):
        """Load sentiment analysis model"""
        model_name = "cardiffnlp/twitter-roberta-base-sentiment-latest"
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
                # Fallback to a simple sentiment classifier
                class SimpleSentiment:
                    def __call__(self, text):
                        # Very basic sentiment analysis
                        positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'awesome', 'love', 'like', 'happy', 'pleased', 'satisfied']
                        negative_words = ['bad', 'terrible', 'awful', 'horrible', 'hate', 'dislike', 'angry', 'sad', 'disappointed', 'frustrated']
                        
                        text_lower = text.lower()
                        pos_count = sum(1 for word in positive_words if word in text_lower)
                        neg_count = sum(1 for word in negative_words if word in text_lower)
                        
                        if pos_count > neg_count:
                            return [{'label': 'POSITIVE', 'score': 0.7}]
                        elif neg_count > pos_count:
                            return [{'label': 'NEGATIVE', 'score': 0.7}]
                        else:
                            return [{'label': 'NEUTRAL', 'score': 0.6}]
                
                self.models[model_name] = SimpleSentiment()
        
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
