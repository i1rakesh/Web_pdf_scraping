import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.processors.pdf import PDFCrawlerStrategy, PDFContentScrapingStrategy
import os # For creating image directory

async def main():
    # Define the directory for saving extracted images
    image_output_dir = "./my_pdf_images"
    os.makedirs(image_output_dir, exist_ok=True)

    # Configure the PDF content scraping strategy
    # Enable image extraction and specify where to save them
    pdf_scraping_cfg = PDFContentScrapingStrategy(
        extract_images=True,
        save_images_locally=True,
        image_save_dir=image_output_dir,
        batch_size=2 # Process 2 pages at a time for demonstration
    )

    # The PDFCrawlerStrategy is needed to tell AsyncWebCrawler how to "crawl" a PDF
    pdf_crawler_cfg = PDFCrawlerStrategy()

    # Configure the overall crawl run
    run_cfg = CrawlerRunConfig(
        scraping_strategy=pdf_scraping_cfg # Use our PDF scraping strategy
    )

    # Initialize the crawler with the PDF-specific crawler strategy
    async with AsyncWebCrawler(crawler_strategy=pdf_crawler_cfg) as crawler:
        pdf_path = os.path.abspath("C:/Users/the1r/Downloads/DEL_BLR_22112023_22421022180.pdf")  # local PDF in current directory
        pdf_url = f"file://{pdf_path}"

        result = await crawler.arun(url=pdf_url, config=run_cfg)

        print(f"Starting PDF processing for: {pdf_url}")
        result = await crawler.arun(url=pdf_url, config=run_cfg)

        if result.success:
            print("\n--- PDF Processing Successful ---")
            print(f"Processed URL: {result.url}")

            print("\n--- Metadata ---")
            for key, value in result.metadata.items():
                print(f"  {key.replace('_', ' ').title()}: {value}")

            if result.markdown and hasattr(result.markdown, 'raw_markdown'):
                print(f"\n--- Extracted Text (Markdown Snippet) ---")
                print(result.markdown.raw_markdown.strip() + "...")
            else:
                print("\nNo text (markdown) content extracted.")

            if result.media and result.media.get("images"):
                print(f"\n--- Image Extraction ---")
                print(f"Extracted {len(result.media['images'])} image(s).")
                for i, img_info in enumerate(result.media["images"][:2]): # Show info for first 2 images
                    print(f"  Image {i+1}:")
                    print(f"    Page: {img_info.get('page')}")
                    print(f"    Format: {img_info.get('format', 'N/A')}")
                    if img_info.get('path'):
                        print(f"    Saved at: {img_info.get('path')}")
            else:
                print("\nNo images were extracted (or extract_images was False).")
        else:
            print(f"\n--- PDF Processing Failed ---")
            print(f"Error: {result.error_message}")

if __name__ == "__main__":
    asyncio.run(main())


# import asyncio
# from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
# from crawl4ai.content_filter_strategy import PruningContentFilter
# from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

# async def main():
#     # Step 1: Create a pruning filter
#     prune_filter = PruningContentFilter(
#         # Lower → more content retained, higher → more content pruned
#         threshold=0.45,           
#         # "fixed" or "dynamic"
#         threshold_type="dynamic",  
#         # Ignore nodes with <5 words
#         min_word_threshold=5      
#     )

#     # Step 2: Insert it into a Markdown Generator
#     md_generator = DefaultMarkdownGenerator(content_filter=prune_filter)

#     # Step 3: Pass it to CrawlerRunConfig
#     config = CrawlerRunConfig(
#         markdown_generator=md_generator
#     )

#     async with AsyncWebCrawler() as crawler:
#         result = await crawler.arun(
#             url="https://news.ycombinator.com", 
#             config=config
#         )

#         if result.success:
#             # 'fit_markdown' is your pruned content, focusing on "denser" text
#             print("Raw Markdown length:", result.markdown.fit_markdown)
            
#         else:
#             print("Error:", result.error_message)

# if __name__ == "__main__":
#     asyncio.run(main())