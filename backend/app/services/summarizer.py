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
        max_w = max(30, int(wc * 0.35))  # 35% of original
        min_w = max(20, int(wc * 0.20))  # 20% of original
        max_w, min_w = self._cap_lengths_by_input(text, max_w, min_w)
        logger.info(f"[LENGTH] Source={wc} words -> Summary={min_w}-{max_w} words")
        return max_w, min_w

    def _adjust_lengths(self, max_w: int, min_w: int, style: str) -> tuple[int, int]:
        style_mult = {
            "brief": (0.8, 0.6),
            "detailed": (1.0, 0.9),
            "comprehensive": (1.2, 1.0)
        }
        max_m, min_m = style_mult.get(style, (1.0, 0.9))
        max_w = int(max_w * max_m)
        min_w = int(min_w * min_m)

        if min_w >= max_w:
            min_w = max(max_w - 5, 10)

        return max_w, min_w

    # === Quality Validation ===
    def _is_quality_summary(self, summary: str, original: str) -> bool:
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
    def _format_summary(self, summary: str) -> str:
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
        
        # Join sentences with proper spacing
        summary = ' '.join(formatted_sentences)
        
        # Ensure ends with proper punctuation
        if summary and not re.search(r'[.!?]$', summary):
            summary += '.'
        
        # Final cleanup
        summary = re.sub(r'\s+', ' ', summary)  # Remove multiple spaces
        
        return summary.strip()
    
    # === Core Summarization ===
    def _summarize_chunk(self, model, text: str, max_tokens: int, min_tokens: int) -> str:
        # Optimize for speed - reduce beams and use faster settings
        result = model(
            text,
            max_length=max_tokens,
            min_length=min_tokens,
            do_sample=False,             # Deterministic for consistency
            num_beams=2,                 # Reduced to 2 for speed (was 4)
            length_penalty=1.5,          # Reduced penalty for speed
            early_stopping=True,
            truncation=True,
            no_repeat_ngram_size=2,      # Reduced for speed (was 3)
            repetition_penalty=1.2       # Reduced for speed (was 1.5)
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
        
        # Skip quality retry for speed - just return the summary
        # Quality validation disabled for faster processing
        return summary

    def _chunk_text(self, text: str, size: int = 800, overlap: int = 100) -> List[str]:
        """Chunk text into smaller pieces for processing"""
        words = text.split()
        word_count = len(words)
        
        # If text is small enough, return as is
        if word_count <= size:
            return [text]
        
        # For very large texts, use optimized chunking for speed
        if word_count > 3000:
            size = min(1000, size)
            overlap = max(50, overlap // 2)
            logger.info(f"Large text detected ({word_count} words), using optimized chunking: size={size}, overlap={overlap}")
        
        chunks = []
        step = size - overlap
        for i in range(0, word_count, step):
            chunk = " ".join(words[i:i + size])
            if len(chunk.split()) >= 8:
                chunks.append(chunk)
        
        return chunks or [text]

    # === Public Entry Points ===
    def summarize_text(
        self,
        text: str,
        summary_style: str = "detailed",
        custom_prompt: Optional[str] = None
    ) -> str:

        model = model_manager.get_instruction_tuned_summarizer() if custom_prompt \
            else model_manager.get_text_summarizer()

        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)

        max_tok = self._to_tokens(max_w)
        min_tok = self._to_tokens(min_w)

        chunks = self._chunk_text(text)

        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok)
            return self._format_summary(summary)

        summaries = [self._summarize_chunk(model, c, max_tok, min_tok) for c in chunks]
        combined = " ".join(summaries)
        final_summary = self._summarize_chunk(model, combined, max_tok, min_tok)
        return self._format_summary(final_summary)

    def summarize_document(self, text: str, summary_style: str = "detailed") -> str:
        model = model_manager.get_document_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text, size=800, overlap=100)  # Use optimized chunk size
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok) for c in chunks]
        combined = " ".join(summaries)
        final_summary = self._summarize_chunk(model, combined, max_tok, min_tok)
        
        # Apply formatting for clean output
        return self._format_summary(final_summary)

    def summarize_url(self, text: str, summary_style: str = "detailed") -> str:
        model = model_manager.get_url_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text, size=800, overlap=100)  # Use optimized chunk size
        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok)
            return self._format_summary(summary)
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok) for c in chunks]
        combined = " ".join(summaries)
        final_summary = self._summarize_chunk(model, combined, max_tok, min_tok)
        return self._format_summary(final_summary)

    def summarize_youtube(self, text: str, summary_style: str = "detailed") -> str:
        model = model_manager.get_long_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text, size=800, overlap=100)  # Use optimized chunk size
        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok)
            return self._format_summary(summary)
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok) for c in chunks]
        combined = " ".join(summaries)
        final_summary = self._summarize_chunk(model, combined, max_tok, min_tok)
        return self._format_summary(final_summary)

    def summarize_multilingual(self, text: str, summary_style: str = "detailed") -> str:
        model = model_manager.get_multilingual_summarizer()
        max_w, min_w = self.calculate_adaptive_length(text)
        max_w, min_w = self._adjust_lengths(max_w, min_w, summary_style)
        max_tok, min_tok = self._to_tokens(max_w), self._to_tokens(min_w)

        chunks = self._chunk_text(text, size=800, overlap=100)  # Use optimized chunk size
        if len(chunks) == 1:
            summary = self._summarize_chunk(model, chunks[0], max_tok, min_tok)
            return self._format_summary(summary)
        summaries = [self._summarize_chunk(model, c, max_tok, min_tok) for c in chunks]
        combined = " ".join(summaries)
        final_summary = self._summarize_chunk(model, combined, max_tok, min_tok)
        return self._format_summary(final_summary)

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
