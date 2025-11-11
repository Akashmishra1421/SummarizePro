"""
Content Extraction & Preprocessing Service
Handles web article URL content extraction and preprocessing
"""

import logging
import requests
from bs4 import BeautifulSoup
import re
from typing import Dict, Any
import trafilatura

logger = logging.getLogger(__name__)

class ContentExtractorService:
    """Extracts and preprocesses content from web URLs"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    async def extract_from_url(self, url: str, max_words: int = 5000) -> Dict[str, Any]:
        """Extract article content from URL with word limit"""
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()

            # Try trafilatura first (best for article extraction)
            content_text = trafilatura.extract(response.text, include_comments=False)

            # If trafilatura fails, fallback to BeautifulSoup extraction
            if not content_text or len(content_text.strip()) < 50:
                logger.info("Trafilatura extraction failed or returned minimal content, using BeautifulSoup")
                content_text = self._extract_with_beautifulsoup(response.content)

            # Extract title
            title_text = self._extract_title(response.text)

            # Clean text
            content_text = self._clean_text(content_text)

            if not content_text or len(content_text.strip()) < 20:
                raise ValueError("Could not extract meaningful content from URL")

            # Limit content length for faster processing
            words = content_text.split()
            if len(words) > max_words:
                logger.info(f"Truncating content from {len(words)} to {max_words} words")
                content_text = ' '.join(words[:max_words])

            return {
                'title': title_text,
                'content': content_text,
                'url': url,
                'word_count': len(content_text.split()),
                'char_count': len(content_text),
                'truncated': len(words) > max_words
            }
        except Exception as e:
            logger.error(f"Error extracting URL content: {str(e)}")
            raise

    def _extract_title(self, html: str) -> str:
        """Extract title from HTML"""
        try:
            soup = BeautifulSoup(html, 'html.parser')

            # Try og:title first
            og_title = soup.find('meta', property='og:title')
            if og_title and og_title.get('content'):
                return og_title['content'].strip()

            # Try title tag
            title = soup.find('title')
            if title:
                return title.get_text().strip()

            # Try h1
            h1 = soup.find('h1')
            if h1:
                return h1.get_text().strip()

            return "Untitled"
        except Exception as e:
            logger.warning(f"Error extracting title: {str(e)}")
            return "Untitled"

    def _extract_with_beautifulsoup(self, content: bytes) -> str:
        """Fallback extraction using BeautifulSoup"""
        soup = BeautifulSoup(content, 'html.parser')

        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe', 'noscript', 'meta', 'link']):
            element.decompose()

        # Try common article selectors
        selectors = [
            'article',
            'main',
            '[role="main"]',
            '.article-content',
            '.post-content',
            '.entry-content',
            '.content',
            '.story-body',
            '.article-body',
            '.post-body',
            '.page-content'
        ]

        for selector in selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                text = content_elem.get_text(separator='\n', strip=True)
                if len(text.split()) > 50:  # Ensure we got substantial content
                    return text

        # Fallback to body
        body = soup.find('body')
        if body:
            return body.get_text(separator='\n', strip=True)

        return ""

    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove multiple newlines
        text = re.sub(r'\n\s*\n', '\n\n', text)
        # Remove multiple spaces
        text = re.sub(r' +', ' ', text)
        # Remove leading/trailing whitespace
        return text.strip()

# Global instance
content_extractor = ContentExtractorService()
