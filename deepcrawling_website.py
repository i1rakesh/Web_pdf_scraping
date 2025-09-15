import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
from crawl4ai.content_scraping_strategy import LXMLWebScrapingStrategy
from crawl4ai.deep_crawling.filters import (
    FilterChain,
    URLPatternFilter,
    DomainFilter,
    ContentTypeFilter
)

async def main():
    # Configure a 2-level deep crawl
    filter_chain = FilterChain([
        # Only include specific content types
        ContentTypeFilter(allowed_types=["text/html"])
    ])

    config = CrawlerRunConfig(
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=2, 
            filter_chain=filter_chain,
            include_external=False,
            max_pages=20,              # Maximum number of pages to crawl (optional)
            score_threshold=0.0  
        ),
        scraping_strategy=LXMLWebScrapingStrategy(),
        verbose=True
    )

    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun("https://echnotek.com/", config=config)

        print(f"Crawled {len(results)} pages in total")

        # Access individual results and extract only the fitted markdown
        for i, result in enumerate(results):
            print(f"\n{'='*50}")
            print(f"PAGE {i+1}")
            print(f"URL: {result.url}")
            print(f"Depth: {result.metadata.get('depth', 0)}")
            print(f"{'='*50}")
            
            # Extract only the fitted markdown content
            if hasattr(result, 'fit_markdown') and result.fit_markdown:
                print("FITTED MARKDOWN:")
                print(result.fit_markdown)
            elif hasattr(result, 'markdown') and result.markdown:
                print("MARKDOWN (fallback):")
                print(result.markdown)
            else:
                print("No markdown content available")
            
            print(f"\n{'='*50}\n")

if __name__ == "__main__":
    asyncio.run(main())