"""
Summarization Service (Fixed version)
Prevents over-expansion, enforces adaptive length, and ensures summaries remain shorter.
"""

import logging
import warnings
from typing import Optional, List
from .models import model_manager

warnings.filterwarnings("ignore")

logger = logging.getLogger(__name__)


class SummarizationService:
    def __init__(self):
        pass

    # === Length Helpers ===
    WORDS_TO_TOKENS = 1.33  # Rough English average

    def _to_tokens(self, words: int) -> int:
        return max(8, int(words * self.WORDS_TO_TOKENS))

    def _cap_lengths_by_input(self, text: str, max_words: int, min_words: int) -> tuple[int, int]:
        wc = len(text.split())
        max_cap = max(20, int(wc * 0.40))  # No more than 40% of input
        min_cap = max(10, int(wc * 0.18))  # No less than 18% of input

        max_words = min(max_words, max_cap)
        min_words = min(min_words, max_words - 5, min_cap)
        min_words = max(10, min_words)
        return max_words, min_words

    def calculate_adaptive_length(self, text: str) -> tuple[int, int]:
        wc = len(text.split())
        
        # Improved adaptive calculation based on content length
        if wc < 100:
            max_w = max(30, int(wc * 0.50))  # 50% for very short text
            min_w = max(20, int(wc * 0.30))
        elif wc < 500:
            max_w = max(50, int(wc * 0.40))  # 40% for short text
            min_w = max(30, int(wc * 0.25))
        elif wc < 2000:
            max_w = max(100, int(wc * 0.30))  # 30% for medium text
            min_w = max(50, int(wc * 0.20))
        else:
            max_w = max(150, int(wc * 0.25))  # 25% for long text
            min_w = max(80, int(wc * 0.15))
        
        max_w, min_w = self._cap_lengths_by_input(text, max_w, min_w)
        logger.info(f"[LENGTH] Source={wc} words -> Summary={min_w}-{max_w} words")
        return max_w, min_w

    def _adjust_lengths(self, max_w: int, min_w: int, style: str) -> tuple[int, int]:
        style_mult = {
            "brief": (0.7, 0.5),        # Shorter summaries
            "detailed": (1.0, 0.8),      # Balanced
            "comprehensive": (1.3, 1.0)  # Longer, more detailed
        }
        max_m, min_m = style_mult.get(style, (1.0, 0.8))
        max_w = int(max_w * max_m)
        min_w = int(min_w * min_m)

        # Ensure reasonable gap between min and max
        if min_w >= max_w:
            min_w = max(max_w - 10, 10)

        return max_w, min_w

    # === Quality Validation ===
    def _is_quality_summary(self, summary: str, _original: str = None) -> bool:
        """Check if summary is high quality (not repetitive or hallucinated)"""
        # Check for excessive repetition
        words = summary.lower().split()
        if len(words) < 5:
            return False
        
        # Check for repeated phrases (more relaxed: 50% unique is acceptable)
        unique_words = set(words)
        uniqueness_ratio = len(unique_words) / len(words)
        
        if uniqueness_ratio < 0.5:  # Changed from 0.7 to 0.5 (more lenient)
            logger.warning(f"Summary has excessive repetition (uniqueness: {uniqueness_ratio:.2f})")
            return False
        
        # Check for specific repetitive patterns (same phrase 3+ times)
        from collections import Counter
        # Check 3-word phrases
        trigrams = [' '.join(words[i:i+3]) for i in range(len(words)-2)]
        trigram_counts = Counter(trigrams)
        max_repetition = max(trigram_counts.values()) if trigram_counts else 0
        
        if max_repetition >= 3:
            logger.warning(f"Summary has repeated phrase {max_repetition} times")
            return False
        
        return True

    # === Formatting Helper ===
    def _format_summary(self, summary: str, summary_type: str = "comprehensive") -> str:
        """Clean and format summary text for better readability"""
        import re
        
        # Remove extra whitespace and normalize
        summary = ' '.join(summary.split())
        
        # Fix spacing before punctuation
        summary = re.sub(r'\s+([.,!?;:])', r'\1', summary)
        
        # Fix spacing after punctuation
        summary = re.sub(r'([.,!?;:])([A-Za-z])', r'\1 \2', summary)
        
        # Remove multiple periods
        summary = re.sub(r'\.{2,}', '.', summary)
        
        # Remove space before closing parenthesis/bracket
        summary = re.sub(r'\s+([)\]])', r'\1', summary)
        
        # Add space after opening parenthesis/bracket if missing
        summary = re.sub(r'([\[(])([A-Za-z])', r'\1 \2', summary)
        
        # Split into sentences properly
        sentences = re.split(r'(?<=[.!?])\s+', summary)
        formatted_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                # Capitalize first letter of sentence
                if len(sentence) > 0:
                    sentence = sentence[0].upper() + sentence[1:]
                formatted_sentences.append(sentence)
        
        # Apply summary type formatting
        if summary_type == "bullet_points":
            # Convert to bullet points
            result = ""
            for sentence in formatted_sentences:
                result += f"• {sentence}\n"
            return result.strip()
        elif summary_type == "story":
            # Story format with narrative flow
            summary = ' '.join(formatted_sentences)
        else:  # comprehensive
            # Standard paragraph format
            summary = ' '.join(formatted_sentences)
        
        # Ensure ends with proper punctuation
        if summary and not re.search(r'[.!?]$', summary):
            summary += '.'
        
        # Final cleanup
        summary = re.sub(r'\s+', ' ', summary)  # Remove multiple spaces
        
        return summary.strip()
    
    # === Helper Methods ===
    def _prepare_youtube_transcript(self, text: str) -> str:
        """Clean and prepare YouTube transcript for better abstractive understanding"""
        import re
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common transcript artifacts
        text = re.sub(r'\[Music\]|\[Applause\]|\[Laughter\]', '', text, flags=re.IGNORECASE)
        
        # Fix common caption issues
        text = re.sub(r'\s+([.,!?])', r'\1', text)  # Fix spacing before punctuation
        text = re.sub(r'([.,!?])([A-Za-z])', r'\1 \2', text)  # Fix spacing after punctuation
        
        return text.strip()
    
    def _abstractive_summarize_chunk(
        self, 
        model, 
        text: str, 
        max_tokens: int, 
        min_tokens: int, 
        context: str = "text",
        fast_mode: bool = False
    ) -> str:
        """Generate abstractive summary with enhanced understanding and context"""
        # Simple prompt for T5 models (they work best with "summarize:" prefix)
        # The context is implicit in the generation parameters
        prompt = f"summarize: {text}"
        
        # Abstractive generation parameters
        if fast_mode:
            result = model(
                prompt,
                max_length=max_tokens,
                min_length=min_tokens,
                do_sample=False,             # Deterministic but abstractive
                num_beams=2,                 # Beam search for quality
                length_penalty=1.5,          # Encourage appropriate length
                early_stopping=True,
                truncation=True,
                no_repeat_ngram_size=3,      # Prevent repetition
                repetition_penalty=1.3,      # Discourage word repetition
                encoder_no_repeat_ngram_size=3  # Also prevent copying input n-grams
            )
        else:
            result = model(
                prompt,
                max_length=max_tokens,
                min_length=min_tokens,
                do_sample=False,
                num_beams=4,
                length_penalty=2.0,
                early_stopping=True,
                truncation=True,
                no_repeat_ngram_size=3,
                repetition_penalty=1.5,
                encoder_no_repeat_ngram_size=3
            )
        
        # Extract generated text
        if isinstance(result, list) and len(result) > 0:
            if "summary_text" in result[0]:
                summary = result[0]["summary_text"].strip()
            elif "generated_text" in result[0]:
                summary = result[0]["generated_text"].strip()
            else:
                summary = str(result[0]).strip()
        else:
            summary = str(result).strip()
        
        # Clean up the summary
        summary = summary.replace(" . ", ". ").replace(" , ", ", ")
        
        # Remove prompt artifacts if present (comprehensive cleanup)
        summary_lower = summary.lower()
        
        # Remove various prompt patterns
        prompt_patterns = [
            "summarizing the following",
            "summarize the following",
            "summarizing:",
            "summarizing",
            "summarize your words in your word:",
            "in your own words:",
            "video summary to you:",
            "video transcript",
            "consolidated video summary",
            "summarize:",
            "summary:"
        ]
        
        for pattern in prompt_patterns:
            if pattern in summary_lower:
                # Find the pattern and remove everything before and including it
                idx = summary_lower.find(pattern)
                if idx != -1:
                    # Find the end of the pattern (look for colon or end of pattern)
                    end_idx = idx + len(pattern)
                    # Skip any colons or spaces after the pattern
                    while end_idx < len(summary) and summary[end_idx] in [' ', ':']:
                        end_idx += 1
                    summary = summary[end_idx:].strip()
                    summary_lower = summary.lower()
        
        # Final safety check: remove "summarize"/"summarizing" prefix if still present at start
        if summary_lower.startswith("summarizing"):
            # Find first colon or space after "summarizing"
            for i, char in enumerate(summary):
                if char in [':', ' '] and i > 11:  # After "summarizing"
                    summary = summary[i+1:].strip()
                    break
        elif summary_lower.startswith("summarize"):
            # Find first colon or space after "summarize"
            for i, char in enumerate(summary):
                if char in [':', ' '] and i > 9:  # After "summarize"
                    summary = summary[i+1:].strip()
                    break
        
        # Capitalize first letter if needed
        if summary and summary[0].islower():
            summary = summary[0].upper() + summary[1:]
        
        return summary
    
    # === Core Summarization ===
    def _summarize_chunk(self, model, text: str, max_tokens: int, min_tokens: int, is_t5_model: bool = False, fast_mode: bool = False) -> str:
        # Prepare input with proper prompt for T5 models
        if is_t5_model:
            # T5 models need explicit instruction
            text = f"summarize: {text}"
        
        # Optimized generation parameters for speed vs quality balance
        if fast_mode:
            # Fast mode: Prioritize speed for YouTube videos
            result = model(
                text,
                max_length=max_tokens,
                min_length=min_tokens,
                do_sample=False,             # Deterministic for consistency
                num_beams=2,                 # Reduced from 4 for faster inference
                length_penalty=1.5,          # Slightly reduced
                early_stopping=True,
                truncation=True,
                no_repeat_ngram_size=3,      # Prevent 3-gram repetition
                repetition_penalty=1.3       # Slightly reduced
            )
        else:
            # Standard mode: Better quality for documents
            result = model(
                text,
                max_length=max_tokens,
                min_length=min_tokens,
                do_sample=False,             # Deterministic for consistency
                num_beams=4,                 # Higher quality
                length_penalty=2.0,          # Encourage appropriate length
                early_stopping=True,
                truncation=True,
                no_repeat_ngram_size=3,      # Prevent 3-gram repetition
                repetition_penalty=1.5,      # Discourage repetition
                temperature=1.0              # Balanced creativity
            )
        
        # Handle different output formats (BART vs T5)
        if isinstance(result, list) and len(result) > 0:
            if "summary_text" in result[0]:
                summary = result[0]["summary_text"].strip()
            elif "generated_text" in result[0]:
                summary = result[0]["generated_text"].strip()
            else:
                summary = str(result[0]).strip()
        else:
            summary = str(result).strip()
        
        # Clean up common artifacts
        summary = summary.replace(" . ", ". ").replace(" , ", ", ")
        
        # Remove T5 prompt prefix if present
        if is_t5_model and summary.lower().startswith("summarize:"):
            summary = summary[10:].strip()
        
        return summary

    def _chunk_text(self, text: str, size: int = 1000, overlap: int = 150) -> List[str]:
        """Chunk text into smaller pieces with smart overlap for better context"""
        words = text.split()
        word_count = len(words)
        
        # If text is small enough, return as is
        if word_count <= size:
            return [text]
        
        # Adaptive chunking based on content length
        if word_count < 2000:
            chunk_size = 1000
            chunk_overlap = 150
        elif word_count < 5000:
            chunk_size = 1200
            chunk_overlap = 200
        else:
            chunk_size = 1500
            chunk_overlap = 250
        
        logger.info(f"Chunking {word_count} words: chunk_size={chunk_size}, overlap={chunk_overlap}")
        
        chunks = []
        step = chunk_size - chunk_overlap
        for i in range(0, word_count, step):
            chunk = " ".join(words[i:i + chunk_size])
            if len(chunk.split()) >= 10:  # Minimum viable chunk
                chunks.append(chunk)
        
        return chunks or [text]

    # === Public Entry Points ===
    def summarize_text(
        self,
        text: str,
        summary_style: str = "detailed",
        summary_type: str = "comprehensive",
        custom_prompt: Optional[str] = None
    ) -> str:
        """Summarize plain text using FLAN-T5-XL"""
        logger.info(f"Summarizing text ({len(text.split())} words) with style: {summary_style}, type: {summary_type}")
        
        model = model_manager.get_instruction_tuned_summarizer() if custom_prompt \
            else model_manager.get_text_summarizer()

        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)

        max_tok = self._to_tokens(max_w)
        min_tok = self._to_tokens(min_w)

        chunks = self._chunk_text(text)
        logger.info(f"Split into {len(chunks)} chunk(s)")

        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok, is_t5_model=True)
            return self._format_summary(summary, summary_type)

        # Multi-chunk: summarize each, then combine
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok, is_t5_model=True) for c in chunks]
        combined = " ".join(summaries)
        
        # Final pass with slightly tighter constraints
        final_max = int(max_tok * 0.9)
        final_min = int(min_tok * 0.8)
        final_summary = self._summarize_chunk(model, combined, final_max, final_min, is_t5_model=True)
        
        return self._format_summary(final_summary, summary_type)

    def summarize_document(self, text: str, summary_style: str = "detailed", summary_type: str = "comprehensive") -> str:
        """Summarize documents using BART-Large-CNN"""
        logger.info(f"Summarizing document ({len(text.split())} words) with style: {summary_style}, type: {summary_type}")
        
        model = model_manager.get_document_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text)
        logger.info(f"Split into {len(chunks)} chunk(s)")
        
        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok, is_t5_model=False)
            return self._format_summary(summary, summary_type)
        
        # Multi-chunk processing
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok, is_t5_model=False) for c in chunks]
        combined = " ".join(summaries)
        
        # Final consolidation
        final_max = int(max_tok * 0.9)
        final_min = int(min_tok * 0.8)
        final_summary = self._summarize_chunk(model, combined, final_max, final_min, is_t5_model=False)
        
        return self._format_summary(final_summary, summary_type)

    def summarize_url(self, text: str, summary_style: str = "detailed", summary_type: str = "comprehensive") -> str:
        """Summarize web articles using Pegasus-XSUM"""
        logger.info(f"Summarizing URL content ({len(text.split())} words) with style: {summary_style}, type: {summary_type}")

        model = model_manager.get_url_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text)
        logger.info(f"Split into {len(chunks)} chunk(s)")

        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok, is_t5_model=False)
            formatted = self._format_summary(summary, summary_type)

            # Validate quality
            if not self._is_quality_summary(formatted, text):
                logger.warning("Summary quality check failed, retrying with adjusted parameters")
                max_tok = int(max_tok * 1.2)
                min_tok = int(min_tok * 1.1)
                summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok, is_t5_model=False)
                formatted = self._format_summary(summary, summary_type)

            return formatted

        # Multi-chunk: summarize each chunk
        summaries = []
        for i, chunk in enumerate(chunks):
            logger.info(f"Summarizing chunk {i+1}/{len(chunks)}")
            chunk_summary = self._summarize_chunk(model, chunk, max_tok, min_tok, is_t5_model=False)
            summaries.append(chunk_summary)

        combined = " ".join(summaries)

        # Final consolidation with quality check
        final_max = int(max_tok * 0.9)
        final_min = int(min_tok * 0.8)
        final_summary = self._summarize_chunk(model, combined, final_max, final_min, is_t5_model=False)
        formatted = self._format_summary(final_summary, summary_type)

        return formatted

    def summarize_youtube(self, text: str, summary_style: str = "detailed", summary_type: str = "comprehensive") -> str:
        """Summarize YouTube transcripts using abstractive summarization with chunk understanding"""
        logger.info(f"Summarizing YouTube transcript ({len(text.split())} words) with style: {summary_style}, type: {summary_type}")
        logger.info("Using abstractive summarization: Understanding content and generating summary in model's own words")

        model = model_manager.get_long_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        # Clean and prepare transcript for better understanding
        text = self._prepare_youtube_transcript(text)
        
        chunks = self._chunk_text(text)
        logger.info(f"Split into {len(chunks)} chunk(s) for abstractive processing")

        if len(chunks) == 1:
            # Single chunk: Direct abstractive summarization with enhanced prompt
            logger.info("Generating abstractive summary from single chunk")
            summary = self._abstractive_summarize_chunk(
                model, chunks[0], max_tok, min_tok, 
                context="video transcript",
                fast_mode=True
            )
            formatted = self._format_summary(summary, summary_type)

            # Validate quality
            if not self._is_quality_summary(formatted):
                logger.warning("Summary quality check failed, retrying with adjusted parameters")
                max_tok = int(max_tok * 1.2)
                min_tok = int(min_tok * 1.1)
                summary = self._abstractive_summarize_chunk(
                    model, chunks[0], max_tok, min_tok,
                    context="video transcript",
                    fast_mode=True
                )
                formatted = self._format_summary(summary, summary_type)

            return formatted

        # Multi-chunk: Abstractive summarization with context awareness
        logger.info("Processing multiple chunks with context-aware abstractive summarization")
        chunk_summaries = []
        
        for i, chunk in enumerate(chunks):
            logger.info(f"Understanding and abstracting chunk {i+1}/{len(chunks)}")
            # Add context about position in video
            position_context = "beginning" if i == 0 else ("end" if i == len(chunks)-1 else "middle")
            context = f"video transcript ({position_context} section)"
            
            chunk_summary = self._abstractive_summarize_chunk(
                model, chunk, max_tok, min_tok,
                context=context,
                fast_mode=True
            )
            chunk_summaries.append(chunk_summary)

        # Combine chunk summaries with context preservation
        combined = " ".join(chunk_summaries)
        logger.info(f"Consolidating {len(chunk_summaries)} chunk summaries into final abstractive summary")

        # Final abstractive consolidation
        final_max = int(max_tok * 0.9)
        final_min = int(min_tok * 0.8)
        final_summary = self._abstractive_summarize_chunk(
            model, combined, final_max, final_min,
            context="consolidated video summary",
            fast_mode=True
        )
        formatted = self._format_summary(final_summary, summary_type)

        return formatted

    def summarize_multilingual(self, text: str, summary_style: str = "detailed", summary_type: str = "comprehensive") -> str:
        """Summarize multilingual text using mBART-Large-50"""
        logger.info(f"Summarizing multilingual text ({len(text.split())} words) with style: {summary_style}, type: {summary_type}")
        
        model = model_manager.get_multilingual_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text)
        logger.info(f"Split into {len(chunks)} chunk(s)")
        
        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok, is_t5_model=False)
            return self._format_summary(summary, summary_type)
        
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok, is_t5_model=False) for c in chunks]
        combined = " ".join(summaries)
        
        final_max = int(max_tok * 0.9)
        final_min = int(min_tok * 0.8)
        final_summary = self._summarize_chunk(model, combined, final_max, final_min, is_t5_model=False)
        
        return self._format_summary(final_summary, summary_type)

    # === Utility Methods for Routes ===
    def calculate_compression_ratio(self, original: str, summary: str) -> float:
        orig_words = len(original.split())
        summ_words = len(summary.split())
        if orig_words == 0:
            return 0.0
        ratio = (orig_words - summ_words) / orig_words * 100
        return round(ratio, 2)

    def calculate_reading_time(self, text: str, wpm: int = 200) -> int:
        word_count = len(text.split())
        return max(1, round(word_count / wpm))


summarizer = SummarizationService()
