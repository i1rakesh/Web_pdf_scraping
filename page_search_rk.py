import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.content_filter_strategy import BM25ContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
import re
from typing import List, Dict, Set
from collections import defaultdict

class ComprehensiveHTMLMatcher:
    """Enhanced HTML content matcher that searches across all HTML attributes and content"""
    
    def __init__(self, user_query: str):
        self.user_query = user_query
        self.query_words = [word.lower().strip() for word in user_query.split() if word.strip()]
        self.query_pattern = '|'.join(re.escape(word) for word in self.query_words)
        
    def find_all_attribute_matches(self, html_content: str) -> Dict[str, List[str]]:
        """Find matches in all HTML attributes"""
        attribute_matches = defaultdict(list)
        
        # Common HTML attributes to search
        attributes = [
            'class', 'id', 'alt', 'title', 'placeholder', 'value', 'name',
            'aria-label', 'aria-describedby', 'role', 'type', 'href', 'src',
            'data-[\\w-]+', 'for', 'content', 'property', 'rel'
        ]
        
        for attr in attributes:
            if attr == 'data-[\\w-]+':
                # Special case for data attributes
                pattern = rf'data-[\w-]+=[\"\']([^\"\']*(?:{self.query_pattern})[^\"\']*)[\"\']'
            else:
                pattern = rf'{attr}=[\"\']([^\"\']*(?:{self.query_pattern})[^\"\']*)[\"\']'
            
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            if matches:
                attribute_matches[attr].extend(matches)
        
        return dict(attribute_matches)
    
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
    #test check in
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
        
        # 1. Find all attribute matches
        print("🔍 ATTRIBUTE MATCHES:")
        attribute_matches = matcher.find_all_attribute_matches(result.html)
        for attr, matches in attribute_matches.items():
            if matches:
                print(f"\n📌 {attr.upper()} attributes:")
                for match in matches[:10]:  # Show first 10
                    print(f"   • {match}")
        
        # 2. Find text content matches
        print("\n🔍 TEXT CONTENT MATCHES:")
        text_matches = matcher.find_text_content_matches(result.html)
        if text_matches:
            for match in text_matches[:2]:  # Show first 15
                print(f"   • {match}")
        
        # 3. Find URL matches
        print("\n🔍 URL MATCHES:")
        url_matches = matcher.find_url_matches(result.html)
        if url_matches:
            for match in url_matches[:2]:
                print(f"   • {match}")
        
        # 4. Find tag matches
        print("\n🔍 HTML TAG MATCHES:")
        tag_matches = matcher.find_tag_matches(result.html)
        if tag_matches:
            for match in tag_matches[:1]:
                print(f"   • {match}")
        
        # 5. Get contextual matches
        print("\n🔍 CONTEXTUAL MATCHES:")
        context_matches = matcher.get_context_around_matches(result.html)
        if context_matches:
            for i, context in enumerate(context_matches[:10]):
                cleaned_context = re.sub(r'<[^>]+>', ' ', context).strip()
                cleaned_context = ' '.join(cleaned_context.split())  # Clean whitespace
                if len(cleaned_context) > 20:
                    print(f"   {i+1}. {cleaned_context}")
        
        # 6. Show BM25 filtered markdown
        print("\n🔍 BM25 FILTERED MARKDOWN:")
        if hasattr(result.markdown, 'fit_markdown') and result.markdown.fit_markdown:
            preview = result.markdown.fit_markdown[:1500]
            print(f"{preview}{'...' if len(result.markdown.fit_markdown) > 1500 else ''}")
        
        # 7. Smart content filtering
        print("\n🔍 SMART FILTERED CONTENT:")
        smart_filter = SmartContentFilter(user_query)
        filtered_content = smart_filter.filter_content(result.html)
        if filtered_content:
            # Extract text from filtered HTML for readability
            text_only = re.sub(r'<[^>]+>', ' ', filtered_content)
            text_only = ' '.join(text_only.split())  # Clean whitespace
            preview = text_only[:1000]
            print(f"{preview}{'...' if len(text_only) > 1000 else ''}")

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
    user_query = "SCHEDULE"  # Change this to test different queries
    target_url = "https://www.spacex.com/rideshare"
    
    # Single query comprehensive search
    await comprehensive_search_approach(user_query, target_url)
    
    # Optional: Multi-query search
    # queries = ["Hub", "model", "dataset", "API"]
    # await multi_query_search(queries, target_url)

if __name__ == "__main__":
    asyncio.run(main())