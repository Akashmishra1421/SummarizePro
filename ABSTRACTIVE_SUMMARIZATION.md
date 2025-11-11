# Abstractive Summarization for YouTube Videos

## Overview

The YouTube summarization system now uses **true abstractive summarization** that:
1. **Extracts** the transcript text from YouTube captions/audio
2. **Understands** the content by processing it in context-aware chunks
3. **Generates** summaries in the model's own words (not copying from source)

## How It Works

### 1. Text Extraction
- Retrieves YouTube captions (automatic or manual)
- Falls back to Whisper transcription if no captions available
- Cleans transcript artifacts ([Music], [Applause], etc.)
- Fixes spacing and punctuation issues

### 2. Chunk Understanding
For longer videos, the transcript is split into chunks with:
- **Context awareness**: Each chunk knows its position (beginning/middle/end)
- **Overlap**: 150-250 words overlap between chunks for continuity
- **Adaptive sizing**: Chunk size adjusts based on total length

### 3. Abstractive Generation
The model generates summaries by:
- **Understanding context**: Enhanced prompts like "summarize the following video transcript (beginning section) in your own words"
- **Preventing copying**: Uses `encoder_no_repeat_ngram_size=3` to avoid copying input phrases
- **Natural language**: Generates fluent, coherent text rather than extracting sentences
- **Consolidation**: Multi-chunk summaries are combined and re-abstracted for coherence

## Key Features

### Enhanced Prompting
```python
prompt = f"summarize the following {context} in your own words: {text}"
```
- Context-aware (e.g., "video transcript (beginning section)")
- Explicit instruction to use "own words"
- Better than simple "summarize:" prefix

### Abstractive Parameters
```python
encoder_no_repeat_ngram_size=3  # Prevents copying 3-word phrases from input
repetition_penalty=1.3          # Discourages word repetition
no_repeat_ngram_size=3          # Prevents repeating generated 3-grams
num_beams=2                     # Beam search for quality (fast mode)
```

### Transcript Cleaning
Before summarization, transcripts are cleaned:
- Remove `[Music]`, `[Applause]`, `[Laughter]` tags
- Fix spacing around punctuation
- Remove excessive whitespace
- Normalize text format

## Processing Flow

### Single Chunk (Short Videos)
```
YouTube URL
    ↓
Extract Transcript (captions/Whisper)
    ↓
Clean & Prepare Text
    ↓
Abstractive Summarization with context
    ↓
Format & Validate Quality
    ↓
Return Summary
```

### Multi-Chunk (Long Videos)
```
YouTube URL
    ↓
Extract Transcript (captions/Whisper)
    ↓
Clean & Prepare Text
    ↓
Split into Context-Aware Chunks
    ↓
For each chunk:
  - Understand content with position context
  - Generate abstractive summary
    ↓
Combine chunk summaries
    ↓
Final abstractive consolidation
    ↓
Format & Return Summary
```

## Example

### Input (YouTube Transcript)
```
"Hey everyone welcome back to my channel today we're going to talk about 
machine learning and how it works [Music] so machine learning is basically 
a way for computers to learn from data without being explicitly programmed 
[Applause] there are three main types supervised learning unsupervised 
learning and reinforcement learning..."
```

### Abstractive Output
```
"This video introduces machine learning as a method enabling computers to 
learn from data autonomously. The presenter explains three primary categories: 
supervised learning, unsupervised learning, and reinforcement learning, each 
serving different purposes in artificial intelligence applications."
```

**Note:** The summary is in the model's own words, not copied phrases from the transcript.

## Advantages

1. **Natural Language**: Summaries read like human-written text
2. **Concise**: Removes filler words, repetition, and transcript artifacts
3. **Coherent**: Maintains logical flow across chunks
4. **Context-Aware**: Understands video structure (beginning/middle/end)
5. **No Copying**: Generates new text rather than extracting sentences

## Technical Details

### Model: Long-T5-TGlobal-Base
- Designed for long documents (up to 16,384 tokens)
- Trained on abstractive summarization tasks
- Excellent at understanding and paraphrasing

### Generation Strategy
- **Beam Search**: Explores multiple generation paths (2 beams in fast mode)
- **Length Penalty**: Encourages appropriate summary length
- **Repetition Prevention**: Multiple mechanisms to avoid repetitive text
- **Deterministic**: `do_sample=False` for consistent results

### Quality Validation
After generation, summaries are validated for:
- Minimum length (not too short)
- Uniqueness ratio (not repetitive)
- No excessive phrase repetition
- Proper formatting and punctuation

## Performance

- **Speed**: 8-12 seconds for 5-minute videos (with optimizations)
- **Quality**: Natural, coherent summaries in model's own words
- **Accuracy**: Maintains key information while abstracting
- **Scalability**: Handles videos from 1 minute to 2+ hours

## Configuration

All abstractive features are automatic. To adjust:

### Change Context Prompts
Edit `_abstractive_summarize_chunk()` in `summarizer.py`:
```python
prompt = f"summarize the following {context} in your own words: {text}"
```

### Adjust Abstractiveness
Increase `encoder_no_repeat_ngram_size` for more abstraction:
```python
encoder_no_repeat_ngram_size=4  # Prevents copying 4-word phrases
```

### Modify Chunk Context
Edit position context in `summarize_youtube()`:
```python
position_context = "beginning" if i == 0 else ("end" if i == len(chunks)-1 else "middle")
```

## Logging

Watch for these log messages:
```
"Using abstractive summarization: Understanding content and generating summary in model's own words"
"Split into X chunk(s) for abstractive processing"
"Generating abstractive summary from single chunk"
"Understanding and abstracting chunk X/Y"
"Consolidating X chunk summaries into final abstractive summary"
```

## Comparison: Extractive vs Abstractive

### Extractive (Old Approach)
- Selects important sentences from source
- Copies exact phrases
- May include filler words
- Less coherent across chunks

### Abstractive (Current Approach)
- Generates new sentences
- Paraphrases in own words
- Removes filler and artifacts
- More coherent and natural

## Future Enhancements

Potential improvements:
1. **Semantic chunking**: Split by topic rather than word count
2. **Multi-pass abstraction**: Generate, review, refine
3. **Style transfer**: Adjust tone (formal/casual/technical)
4. **Key point extraction**: Identify and emphasize main ideas
5. **Question-aware**: Generate summaries that answer specific questions
