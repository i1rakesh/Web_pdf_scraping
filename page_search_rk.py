import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.content_filter_strategy import BM25ContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
import re
from typing import List, Dict, Set, Tuple
from collections import defaultdict

class ComprehensiveHTMLMatcher:
    """Enhanced HTML content matcher that searches across all HTML attributes and content"""
    
    def __init__(self, user_query: str):
        self.user_query = user_query
        self.query_words = [word.lower().strip() for word in user_query.split() if word.strip()]
        self.query_pattern = '|'.join(re.escape(word) for word in self.query_words)
        
    def find_text_content_matches(self, html_content: str) -> List[str]:
        """Find matches in text content between HTML tags"""
        # Remove script and style tags first
        cleaned_html = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        
        # Extract text content between tags
        text_matches = []
        text_pattern = r'>([^<]*(?:' + self.query_pattern + r')[^<]*)<'
        matches = re.findall(text_pattern, cleaned_html, re.IGNORECASE)
        
        for match in matches:
            cleaned_match = match.strip()
            if cleaned_match and len(cleaned_match) > 2:  # Avoid very short matches
                text_matches.append(cleaned_match)
        
        return text_matches
    
    def find_tag_matches(self, html_content: str) -> List[str]:
        """Find HTML tags that contain query terms"""
        tag_pattern = rf'<[^>]*(?:{self.query_pattern})[^>]*>'
        matches = re.findall(tag_pattern, html_content, re.IGNORECASE)
        return matches
    
    def find_url_matches(self, html_content: str) -> List[str]:
        """Find URLs (href, src) that contain query terms"""
        url_patterns = [
            rf'href=[\"\']([^\"\']*(?:{self.query_pattern})[^\"\']*)[\"\']',
            rf'src=[\"\']([^\"\']*(?:{self.query_pattern})[^\"\']*)[\"\']'
        ]
        
        url_matches = []
        for pattern in url_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            url_matches.extend(matches)
        
        return url_matches
    
    def get_context_around_matches(self, html_content: str, context_length: int = 200) -> List[str]:
        """Get context around each match for better understanding"""
        contexts = []
        for word in self.query_words:
            pattern = rf'.{{0,{context_length}}}{re.escape(word)}.{{0,{context_length}}}'
            matches = re.findall(pattern, html_content, re.IGNORECASE | re.DOTALL)
            contexts.extend(matches)
        
        return contexts
    
    def find_partial_matches_with_threshold(self, html_content: str, threshold: float = 0.3) -> List[Tuple[str, float]]:
        """Find content that partially matches query words with a minimum threshold"""
        # Extract all text content from HTML
        text_content = re.sub(r'<[^>]+>', ' ', html_content)
        text_content = ' '.join(text_content.split())  # Clean whitespace
        
        # Split into sentences/chunks for analysis
        sentences = re.split(r'[.!?]\s+|[\n\r]+', text_content)
        
        matches_with_scores = []
        
        for sentence in sentences:
            if len(sentence.strip()) < 10:  # Skip very short sentences
                continue
                
            # Calculate word matching score
            sentence_words = set(word.lower().strip() for word in sentence.split())
            query_words_set = set(self.query_words)
            
            # Calculate similarity score
            if query_words_set:
                matching_words = sentence_words.intersection(query_words_set)
                similarity_score = len(matching_words) / len(query_words_set)
                
                if similarity_score >= threshold:
                    matches_with_scores.append((sentence.strip(), similarity_score))
        
        # Sort by similarity score (highest first)
        matches_with_scores.sort(key=lambda x: x[1], reverse=True)
        return matches_with_scores
    
    def find_semantic_similar_content(self, html_content: str, threshold: float = 0.2) -> List[Tuple[str, float]]:
        """Find content that contains words similar to query terms"""
        # Extract all text content
        text_content = re.sub(r'<[^>]+>', ' ', html_content)
        text_content = ' '.join(text_content.split())
        
        # Split into meaningful chunks
        chunks = re.split(r'[.!?]\s+|[\n\r]+', text_content)
        
        similar_matches = []
        
        for chunk in chunks:
            if len(chunk.strip()) < 15:
                continue
            
            chunk_lower = chunk.lower()
            similarity_score = 0
            
            # Check for partial word matches and related terms
            for query_word in self.query_words:
                query_lower = query_word.lower()
                
                # Exact match (highest score)
                if query_lower in chunk_lower:
                    similarity_score += 1.0
                    continue
                
                # Partial matches (substring)
                if len(query_lower) >= 4:
                    for i in range(len(query_lower) - 2):
                        substring = query_lower[i:i+3]
                        if substring in chunk_lower:
                            similarity_score += 0.3
                
                # Check for words that start with query word
                chunk_words = chunk_lower.split()
                for word in chunk_words:
                    if word.startswith(query_lower[:min(len(query_lower), 4)]) and len(query_lower) >= 3:
                        similarity_score += 0.4
            
            # Normalize score
            normalized_score = similarity_score / len(self.query_words)
            
            if normalized_score >= threshold:
                similar_matches.append((chunk.strip(), normalized_score))
        
        # Sort by similarity score
        similar_matches.sort(key=lambda x: x[1], reverse=True)
        return similar_matches

class SmartContentFilter:
    """Enhanced content filter that combines multiple matching strategies"""
    
    def __init__(self, user_query: str, relevance_threshold: float = 0.1):
        self.matcher = ComprehensiveHTMLMatcher(user_query)
        self.relevance_threshold = relevance_threshold
        
    def calculate_section_relevance(self, section: str) -> float:
        """Calculate relevance score for a section"""
        score = 0
        section_lower = section.lower()
        
        for word in self.matcher.query_words:
            # Count occurrences and weight by position/context
            word_count = section_lower.count(word.lower())
            if word_count > 0:
                score += word_count
                
                # Bonus for matches in important attributes
                if re.search(rf'class=[\"\'][^\"\']*{re.escape(word)}[^\"\']*[\"\']', section, re.IGNORECASE):
                    score += 2
                if re.search(rf'id=[\"\'][^\"\']*{re.escape(word)}[^\"\']*[\"\']', section, re.IGNORECASE):
                    score += 3
                if re.search(rf'<h[1-6][^>]*>[^<]*{re.escape(word)}[^<]*</h[1-6]>', section, re.IGNORECASE):
                    score += 4
        
        return score / max(len(section), 1000)  # Normalize by section length
    
    def filter_content(self, html_content: str) -> str:
        """Filter HTML content based on relevance to query"""
        # Split content into meaningful sections
        section_patterns = [
            r'<div[^>]*>.*?</div>',
            r'<section[^>]*>.*?</section>',
            r'<article[^>]*>.*?</article>',
            r'<main[^>]*>.*?</main>',
            r'<header[^>]*>.*?</header>',
            r'<nav[^>]*>.*?</nav>'
        ]
        
        relevant_sections = []
        
        for pattern in section_patterns:
            sections = re.findall(pattern, html_content, re.DOTALL | re.IGNORECASE)
            for section in sections:
                relevance = self.calculate_section_relevance(section)
                if relevance >= self.relevance_threshold:
                    relevant_sections.append((section, relevance))
        
        # Sort by relevance and return top sections
        relevant_sections.sort(key=lambda x: x[1], reverse=True)
        return '\n'.join([section for section, _ in relevant_sections])

async def comprehensive_search_approach(user_query: str, url: str):
    """Comprehensive approach using enhanced BM25 and custom matching"""
    
    print(f"=== COMPREHENSIVE SEARCH FOR: '{user_query}' ===\n")
    
    # 1) Enhanced BM25 filter
    bm25_filter = BM25ContentFilter(
        user_query=user_query,
        bm25_threshold=0.05,  # Very low threshold to catch more content
    )
    
    md_generator = DefaultMarkdownGenerator(content_filter=bm25_filter)
    config = CrawlerRunConfig(markdown_generator=md_generator)
    
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url, config=config)
        
        if not result.success:
            print(f"Error: {result.error_message}")
            return
        
        # Initialize comprehensive matcher
        matcher = ComprehensiveHTMLMatcher(user_query)
        
        # Track if we found any exact matches
        found_exact_matches = False
        
        # 1. Find text content matches
        print("🔍 TEXT CONTENT MATCHES:")
        text_matches = matcher.find_text_content_matches(result.html)
        if text_matches:
            found_exact_matches = True
            for match in text_matches[:5]:  # Show first 5
                print(f"   • {match}")
        else:
            print("   No exact text content matches found.")
        
        # 2. Find URL matches
        print("\n🔍 URL MATCHES:")
        url_matches = matcher.find_url_matches(result.html)
        if url_matches:
            found_exact_matches = True
            for match in url_matches[:3]:
                print(f"   • {match}")
        else:
            print("   No URL matches found.")
        
        # 3. Find tag matches
        print("\n🔍 HTML TAG MATCHES:")
        tag_matches = matcher.find_tag_matches(result.html)
        if tag_matches:
            found_exact_matches = True
            for match in tag_matches[:2]:
                print(f"   • {match}")
        else:
            print("   No HTML tag matches found.")
        
        # 4. Get contextual matches
        print("\n🔍 CONTEXTUAL MATCHES:")
        context_matches = matcher.get_context_around_matches(result.html)
        if context_matches:
            found_exact_matches = True
            for i, context in enumerate(context_matches[:5]):
                cleaned_context = re.sub(r'<[^>]+>', ' ', context).strip()
                cleaned_context = ' '.join(cleaned_context.split())  # Clean whitespace
                if len(cleaned_context) > 10:
                    print(f"   {i+1}. {cleaned_context}")
        else:
            print("   No contextual matches found.")
        
        # 5. Show BM25 filtered markdown
        print("\n🔍 BM25 FILTERED MARKDOWN:")
        if hasattr(result.markdown, 'fit_markdown') and result.markdown.fit_markdown:
            found_exact_matches = True
            preview = result.markdown.fit_markdown[:1500]
            print(f"{preview}{'...' if len(result.markdown.fit_markdown) > 1500 else ''}")
        else:
            print("   No BM25 filtered content found.")
        
        # 6. Smart content filtering
        print("\n🔍 SMART FILTERED CONTENT:")
        smart_filter = SmartContentFilter(user_query)
        filtered_content = smart_filter.filter_content(result.html)
        if filtered_content:
            found_exact_matches = True
            # Extract text from filtered HTML for readability
            text_only = re.sub(r'<[^>]+>', ' ', filtered_content)
            text_only = ' '.join(text_only.split())  # Clean whitespace
            preview = text_only[:1000]
            print(f"{preview}{'...' if len(text_only) > 1000 else ''}")
        else:
            print("   No smart filtered content found.")
        
        # FALLBACK MECHANISM: If no exact matches found, look for partial/similar matches
        if not found_exact_matches:
            print(f"\n⚠️ No exact matches found for '{user_query}'. Searching for similar content...")
            
            # Try partial matches with word matching
            print("\n🔍 PARTIAL MATCHES (Word Threshold = 0.3):")
            partial_matches = matcher.find_partial_matches_with_threshold(result.html, threshold=0.3)
            if partial_matches:
                for i, (match, score) in enumerate(partial_matches[:5], 1):
                    print(f"   {i}. [Score: {score:.2f}] {match}")
            else:
                print("   No partial matches found with threshold 0.3")
            
            # Try semantic similarity with lower threshold
            print("\n🔍 SEMANTIC SIMILAR CONTENT (Similarity Threshold = 0.2):")
            similar_matches = matcher.find_semantic_similar_content(result.html, threshold=0.2)
            if similar_matches:
                for i, (match, score) in enumerate(similar_matches[:5], 1):
                    print(f"   {i}. [Score: {score:.2f}] {match}")
            else:
                print("   No semantically similar content found.")
            
            # If still nothing found, try with very low threshold
            if not partial_matches and not similar_matches:
                print("\n🔍 RELAXED SEARCH (Very Low Threshold = 0.1):")
                relaxed_matches = matcher.find_semantic_similar_content(result.html, threshold=0.1)
                if relaxed_matches:
                    for i, (match, score) in enumerate(relaxed_matches[:3], 1):
                        print(f"   {i}. [Score: {score:.2f}] {match}")
                else:
                    print("   No content found even with relaxed criteria.")

async def multi_query_search(queries: List[str], url: str):
    """Search for multiple queries simultaneously"""
    
    print("=== MULTI-QUERY SEARCH ===\n")
    
    for i, query in enumerate(queries, 1):
        print(f"\n{'='*20} QUERY {i}: '{query}' {'='*20}")
        await comprehensive_search_approach(query, url)
        print("\n")

async def main():
    """Main function demonstrating both approaches"""
    
    # Configuration
    user_query = "windows"  # Change this to test different queries
    target_url = "https://www.google.com/search?q=windows+11+shortcut"
    
    # Single query comprehensive search
    await comprehensive_search_approach(user_query, target_url)
    
    # Optional: Multi-query search
    # queries = ["Hub", "model", "dataset", "API"]
    # await multi_query_search(queries, target_url)

if __name__ == "__main__":
    asyncio.run(main())