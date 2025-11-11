# YouTube Summarization Complete Flow

## Step-by-Step Process

### Step 1: Text Extraction
**File:** `backend/app/services/speech_to_text.py`

```python
async def extract_transcript(youtube_url):
    # 1. Get video metadata
    video_info = await _get_video_info(youtube_url)
    video_id = video_info['id']
    
    # 2. Check cache (instant if cached)
    if video_id in cache:
        return cached_transcript
    
    # 3. Try to get captions (4-pass strategy)
    transcript = await _get_captions(video_info)
    #   Pass 1: English automatic captions
    #   Pass 2: English manual subtitles  
    #   Pass 3: Any language automatic captions
    #   Pass 4: Any language manual subtitles
    
    # 4. Fallback to Whisper if no captions
    if not transcript:
        transcript = await _transcribe_audio(youtube_url)
    
    # 5. Cache and return
    return {
        'title': title,
        'transcript': transcript,
        'duration': duration,
        'video_id': video_id,
        'word_count': word_count
    }
```

**Output:** Raw transcript text with timestamps removed

---

### Step 2: Text Preparation
**File:** `backend/app/services/summarizer.py`

```python
def _prepare_youtube_transcript(text):
    # 1. Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # 2. Remove transcript artifacts
    text = remove('[Music]', '[Applause]', '[Laughter]')
    
    # 3. Fix punctuation spacing
    text = fix_spacing_before_punctuation()
    text = fix_spacing_after_punctuation()
    
    return clean_text
```

**Output:** Clean, properly formatted text ready for summarization

---

### Step 3: Chunk Understanding
**File:** `backend/app/services/summarizer.py`

```python
def _chunk_text(text):
    # Adaptive chunking based on length
    if word_count < 2000:
        chunk_size = 1000, overlap = 150
    elif word_count < 5000:
        chunk_size = 1200, overlap = 200
    else:
        chunk_size = 1500, overlap = 250
    
    # Create overlapping chunks
    chunks = []
    for i in range(0, word_count, step):
        chunk = words[i:i + chunk_size]
        chunks.append(chunk)
    
    return chunks
```

**Output:** List of text chunks with overlap for context

---

### Step 4: Abstractive Summarization
**File:** `backend/app/services/summarizer.py`

#### Single Chunk (Short Videos)
```python
def summarize_youtube(text):
    # 1. Prepare text
    text = _prepare_youtube_transcript(text)
    
    # 2. Calculate adaptive length
    max_words, min_words = calculate_adaptive_length(text)
    
    # 3. Generate abstractive summary
    summary = _abstractive_summarize_chunk(
        model=long_t5_model,
        text=text,
        context="video transcript",
        fast_mode=True
    )
    
    # 4. Format and validate
    formatted = _format_summary(summary)
    if not _is_quality_summary(formatted):
        # Retry with adjusted parameters
        summary = retry_with_longer_length()
    
    return formatted
```

#### Multi-Chunk (Long Videos)
```python
def summarize_youtube(text):
    # 1. Prepare and chunk
    text = _prepare_youtube_transcript(text)
    chunks = _chunk_text(text)
    
    # 2. Summarize each chunk with context
    chunk_summaries = []
    for i, chunk in enumerate(chunks):
        # Determine position context
        position = "beginning" if i == 0 else 
                  ("end" if i == last else "middle")
        
        # Generate abstractive summary
        summary = _abstractive_summarize_chunk(
            model=long_t5_model,
            text=chunk,
            context=f"video transcript ({position} section)",
            fast_mode=True
        )
        chunk_summaries.append(summary)
    
    # 3. Consolidate chunk summaries
    combined = " ".join(chunk_summaries)
    
    # 4. Final abstractive consolidation
    final_summary = _abstractive_summarize_chunk(
        model=long_t5_model,
        text=combined,
        context="consolidated video summary",
        fast_mode=True
    )
    
    # 5. Format and return
    return _format_summary(final_summary)
```

---

### Step 5: Abstractive Generation Details
**File:** `backend/app/services/summarizer.py`

```python
def _abstractive_summarize_chunk(model, text, context, fast_mode):
    # 1. Create enhanced prompt
    prompt = f"summarize the following {context} in your own words: {text}"
    
    # 2. Generate with abstractive parameters
    result = model(
        prompt,
        max_length=max_tokens,
        min_length=min_tokens,
        do_sample=False,              # Deterministic
        num_beams=2,                  # Fast mode (4 for standard)
        length_penalty=1.5,           # Encourage proper length
        early_stopping=True,
        truncation=True,
        no_repeat_ngram_size=3,       # No repeated 3-grams in output
        repetition_penalty=1.3,       # Discourage word repetition
        encoder_no_repeat_ngram_size=3  # Don't copy 3-grams from input
    )
    
    # 3. Extract and clean summary
    summary = extract_text_from_result(result)
    summary = clean_up_artifacts(summary)
    
    return summary
```

**Key Parameters:**
- `encoder_no_repeat_ngram_size=3`: **Prevents copying phrases from input** (key for abstraction)
- `no_repeat_ngram_size=3`: Prevents repetition in output
- `num_beams=2`: Explores multiple generation paths for quality
- `do_sample=False`: Deterministic (same input = same output)

---

### Step 6: Quality Validation & Formatting
**File:** `backend/app/services/summarizer.py`

```python
def _is_quality_summary(summary):
    # 1. Check minimum length
    if len(words) < 5:
        return False
    
    # 2. Check uniqueness (not repetitive)
    unique_ratio = len(unique_words) / len(words)
    if unique_ratio < 0.5:
        return False
    
    # 3. Check for repeated phrases
    trigrams = get_3_word_phrases(summary)
    max_repetition = max(trigram_counts)
    if max_repetition >= 3:
        return False
    
    return True

def _format_summary(summary):
    # 1. Normalize whitespace
    # 2. Fix punctuation spacing
    # 3. Remove multiple periods
    # 4. Capitalize sentences
    # 5. Ensure proper ending punctuation
    
    return formatted_summary
```

---

## Complete Example

### Input
```
YouTube URL: https://www.youtube.com/watch?v=abc123
Video: "Introduction to Machine Learning" (10 minutes)
```

### Processing

**1. Extract Transcript (2-3 seconds)**
```
Raw transcript: "hey everyone welcome back [Music] today we're talking 
about machine learning which is super cool [Applause] so basically 
machine learning lets computers learn from data..."
(1500 words)
```

**2. Prepare Text (< 1 second)**
```
Clean transcript: "hey everyone welcome back today we're talking about 
machine learning which is super cool so basically machine learning lets 
computers learn from data..."
(1450 words, artifacts removed)
```

**3. Chunk (< 1 second)**
```
Chunks: 2 chunks
- Chunk 1: 1000 words (beginning section)
- Chunk 2: 600 words (end section, 150 word overlap)
```

**4. Abstractive Summarization (6-8 seconds)**
```
Chunk 1 summary: "The video introduces machine learning as a technology 
enabling computers to learn from data autonomously. The presenter explains 
fundamental concepts including supervised and unsupervised learning..."

Chunk 2 summary: "The discussion concludes with practical applications 
of machine learning in various industries, emphasizing its transformative 
potential for solving complex problems..."
```

**5. Consolidation (2-3 seconds)**
```
Final summary: "This video provides a comprehensive introduction to 
machine learning, explaining how computers can learn from data without 
explicit programming. The presenter covers fundamental concepts including 
supervised and unsupervised learning, and discusses practical applications 
across various industries, highlighting machine learning's transformative 
potential for solving complex problems."
```

### Output
```json
{
  "summary": "This video provides a comprehensive introduction to machine learning...",
  "keywords": ["machine learning", "data", "supervised learning", "applications"],
  "topics": ["Machine Learning Fundamentals", "Practical Applications"],
  "sentiment": {"label": "positive", "score": 0.92},
  "metadata": {
    "original_word_count": 1450,
    "summary_word_count": 65,
    "compression_ratio": 0.045,
    "video_duration": 600,
    "content_type": "youtube"
  }
}
```

---

## Performance Metrics

| Video Length | Extraction | Processing | Total Time |
|-------------|-----------|-----------|-----------|
| 2-5 min     | 2-3s      | 6-8s      | 8-12s     |
| 5-10 min    | 2-3s      | 8-12s     | 10-15s    |
| 10-20 min   | 2-4s      | 12-18s    | 15-22s    |
| 20+ min     | 3-5s      | 18-30s    | 22-35s    |

**Cached videos:** 6-9 seconds (instant transcript + processing)

---

## Key Differences: Extractive vs Abstractive

### Extractive (Not Used)
```
Input: "hey everyone welcome back today we're talking about machine learning"
Output: "today we're talking about machine learning" (copied sentence)
```

### Abstractive (Current)
```
Input: "hey everyone welcome back today we're talking about machine learning"
Output: "The video introduces machine learning concepts" (generated text)
```

**Abstractive is better because:**
- ✅ Natural, fluent language
- ✅ Removes filler words ("hey everyone")
- ✅ Paraphrases in own words
- ✅ More concise and coherent
- ✅ Better for video transcripts with casual speech

---

## Testing the Flow

### Test 1: Short Video
```bash
curl -X POST http://localhost:8000/api/summarize/youtube \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=SHORT_VIDEO"}'
```

### Test 2: Long Video
```bash
curl -X POST http://localhost:8000/api/summarize/youtube \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=LONG_VIDEO"}'
```

### Test 3: Cached Video (repeat)
```bash
# Run same request again - should be much faster
curl -X POST http://localhost:8000/api/summarize/youtube \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=SHORT_VIDEO"}'
```

### Check Logs
```bash
# Look for these messages:
"✓ Retrieved automatic captions"  # Caption extraction working
"Using abstractive summarization"  # Abstractive mode active
"Understanding and abstracting chunk X/Y"  # Multi-chunk processing
"Using cached transcript"  # Cache hit
```
