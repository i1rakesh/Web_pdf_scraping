# import fitz  # PyMuPDF
# import os

# # Input PDF
# pdf_path = "C:/Users/Administrator/Downloads/FranchiseBrands.pdf"

# # Output folders
# output_text_file = "annual-report.txt"
# output_images_folder = "pdf_images"
# os.makedirs(output_images_folder, exist_ok=True)

# # Open the PDF
# pdf_document = fitz.open(pdf_path)

# # Save all text into a TXT file
# with open(output_text_file, "w", encoding="utf-8") as f:
#     for page_num in range(len(pdf_document)):
#         page = pdf_document[page_num]

#         # --- Extract text ---
#         text = page.get_text()
#         f.write(f"\n--- Page {page_num + 1} ---\n")
#         f.write(text + "\n")

#         # --- Render page as image ---
#         pix = page.get_pixmap(dpi=150)  # 150 DPI is good quality
#         image_path = os.path.join(output_images_folder, f"page_{page_num + 1}.png")
#         pix.save(image_path)

# print(f"✅ Done! Text saved to {output_text_file} and images saved in {output_images_folder}/")

# from pdfminer.high_level import extract_text

# pdf_path = "C:/Users/Administrator/Downloads/Franchise_Brands_AR24-1-20.pdf"

# text = extract_text(pdf_path)
# print(text)


# import pdfplumber
# from pdfminer.high_level import extract_pages
# from pdfminer.layout import LTChar

# def extract_bold(pdf_path, page_num=0):
#     with pdfplumber.open(pdf_path) as pdf:
#         page = pdf.pages[page_num]
#         bold = page.filter(lambda o: o["object_type"] == "char" and "Bold" in o["fontname"])
#         return bold.extract_text()

# def extract_with_pdfminer(pdf_path):
#     result = []
#     for page_layout in extract_pages(pdf_path):
#         for element in page_layout:
#             if isinstance(element, LTChar) and "Bold" in element.fontname:
#                 result.append((element.get_text(), element.fontname, element.size))
#     return result

# def extract_tables_pymupdf(pdf_path, page_num=0):
#     import fitz  # PyMuPDF
#     doc = fitz.open(pdf_path)
#     page = doc[page_num]
#     tables = page.find_tables()
#     return tables
# pdf_path = "C:/Users/Administrator/Downloads/Franchise_Brands_AR24-1-20.pdf"

# print("Bold (pdfplumber):", extract_bold(pdf_path))
# print("Bold (pdfminer):", extract_with_pdfminer(pdf_path))
# print("Tables (PyMuPDF):", extract_tables_pymupdf(pdf_path))


# import asyncio
# from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
# from crawl4ai.processors.pdf import PDFCrawlerStrategy, PDFContentScrapingStrategy
# import os # For creating image directory

# async def main():
#     # Define the directory for saving extracted images
#     image_output_dir = "./my_pdf_images"
#     os.makedirs(image_output_dir, exist_ok=True)

#     # Configure the PDF content scraping strategy
#     # Enable image extraction and specify where to save them
#     pdf_scraping_cfg = PDFContentScrapingStrategy(
#         extract_images=True,
#         save_images_locally=True,
#         image_save_dir=image_output_dir,
#         batch_size=2 # Process 2 pages at a time for demonstration
#     )

#     # The PDFCrawlerStrategy is needed to tell AsyncWebCrawler how to "crawl" a PDF
#     pdf_crawler_cfg = PDFCrawlerStrategy()

#     # Configure the overall crawl run
#     run_cfg = CrawlerRunConfig(
#         scraping_strategy=pdf_scraping_cfg # Use our PDF scraping strategy
#     )

#     # Initialize the crawler with the PDF-specific crawler strategy
#     async with AsyncWebCrawler(crawler_strategy=pdf_crawler_cfg) as crawler:
#         pdf_path = os.path.abspath("C:/Users/Administrator/Downloads/upload_pdf/Franchise_Brands_AR24-1-20.pdf")  # local PDF in current directory
#         pdf_url = f"file://{pdf_path}"

#         result = await crawler.arun(url=pdf_url, config=run_cfg)

#         print(f"Starting PDF processing for: {pdf_url}")
#         result = await crawler.arun(url=pdf_url, config=run_cfg)

#         if result.success:
#             print("\n--- PDF Processing Successful ---")
#             print(f"Processed URL: {result.url}")

#             print("\n--- Metadata ---")
#             for key, value in result.metadata.items():
#                 print(f"  {key.replace('_', ' ').title()}: {value}")

#             if result.markdown and hasattr(result.markdown, 'raw_markdown'):
#                 print(f"\n--- Extracted Text (Markdown Snippet) ---")
#                 print(result.markdown.raw_markdown.strip() + "...")
#             else:
#                 print("\nNo text (markdown) content extracted.")

#             if result.media and result.media.get("images"):
#                 print(f"\n--- Image Extraction ---")
#                 print(f"Extracted {len(result.media['images'])} image(s).")
#                 for i, img_info in enumerate(result.media["images"][:2]): # Show info for first 2 images
#                     print(f"  Image {i+1}:")
#                     print(f"    Page: {img_info.get('page')}")
#                     print(f"    Format: {img_info.get('format', 'N/A')}")
#                     if img_info.get('path'):
#                         print(f"    Saved at: {img_info.get('path')}")
#             else:
#                 print("\nNo images were extracted (or extract_images was False).")
#         else:
#             print(f"\n--- PDF Processing Failed ---")
#             print(f"Error: {result.error_message}")

# if __name__ == "__main__":
#     asyncio.run(main())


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







# import asyncio
# from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
# from crawl4ai.content_filter_strategy import BM25ContentFilter
# from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
# import re

# async def main():
#     # User query - make this dynamic
#     user_query = "Hub"
    
#     # 1) BM25 filter with weakest threshold
#     bm25_filter = BM25ContentFilter(
#         user_query=user_query,
#         bm25_threshold=0.1,  # 👈 weakest filter, keeps almost everything
#     )

#     # 2) Insert into a Markdown Generator
#     md_generator = DefaultMarkdownGenerator(content_filter=bm25_filter)

#     # 3) Pass to crawler config
#     config = CrawlerRunConfig(markdown_generator=md_generator)

#     async with AsyncWebCrawler() as crawler:
#         result = await crawler.arun(
#             url="https://huggingface.co/docs",
#             config=config
#         )
#         if result.success:
#             # print("\n--- Raw HTML Content ---\n")
#             # print(result.html[:2000] + "..." if len(result.html) > 2000 else result.html)
            
#             # print("\n--- Cleaned HTML Content ---\n")
#             # print(result.cleaned_html[:2000] + "..." if len(result.cleaned_html) > 2000 else result.cleaned_html)
            
#             # print("\n--- Filtered Markdown (BM25 query-based) ---\n")
#             # print(result.markdown.fit_markdown)
            
#             # # Search for specific attributes in HTML using dynamic query terms
#             # print("\n--- Searching in HTML for specific patterns ---\n")
            
#             import re
            
#             # Extract words from user query for pattern matching
#             query_words = user_query.lower().split()
#             query_pattern = '|'.join(re.escape(word) for word in query_words)
            
#             # Find all class attributes
#             class_matches = re.findall(rf'class="([^"]*(?:{query_pattern})[^"]*)"', result.html, re.IGNORECASE)
#             if class_matches:
#                 print(f"Found classes containing '{user_query}' keywords:")
#                 for match in class_matches[:10]:  # Show first 10 matches
#                     print(f"  - {match}")
            
#             # Find all alt attributes
#             alt_matches = re.findall(rf'alt="([^"]*(?:{query_pattern})[^"]*)"', result.html, re.IGNORECASE)
#             if alt_matches:
#                 print(f"\nFound alt attributes containing '{user_query}' keywords:")
#                 for match in alt_matches[:10]:
#                     print(f"  - {match}")
            
#             # Find all id attributes
#             id_matches = re.findall(rf'id="([^"]*(?:{query_pattern})[^"]*)"', result.html, re.IGNORECASE)
#             if id_matches:
#                 print(f"\nFound id attributes containing '{user_query}' keywords:")
#                 for match in id_matches[:10]:
#                     print(f"  - {match}")
            
#             # Find data attributes
#             data_matches = re.findall(rf'data-[^=]*="([^"]*(?:{query_pattern})[^"]*)"', result.html, re.IGNORECASE)
#             if data_matches:
#                 print(f"\nFound data attributes containing '{user_query}' keywords:")
#                 for match in data_matches[:10]:
#                     print(f"  - {match}")
                    
#         else:
#             print("Error:", result.error_message)

# # Alternative approach: Custom content filter that searches HTML
# class HTMLContentFilter:
#     def __init__(self, user_query):
#         self.user_query = user_query
#         # Extract words from user query and create regex patterns
#         query_words = user_query.lower().split()
#         self.query_pattern = '|'.join(re.escape(word) for word in query_words)
    
#     def filter_content(self, html_content):
#         """Filter HTML content based on search terms in various attributes"""
#         import re
        
#         filtered_sections = []
        
#         # Split HTML into sections (you can adjust this logic)
#         sections = re.split(r'<(?:div|section|article|main)[^>]*>', html_content)
        
#         for section in sections:
#             # Check if any search term appears in the section
#             if re.search(self.query_pattern, section, re.IGNORECASE):
#                 filtered_sections.append(section)
        
#         return '\n'.join(filtered_sections)

# async def alternative_approach():
#     """Alternative approach using custom HTML filtering"""
    
#     # Use the same user query
#     user_query = "Hub"
    
#     async with AsyncWebCrawler() as crawler:
#         result = await crawler.arun(
#             url="https://huggingface.co/docs"
#         )
#         if result.success:
#             # Custom HTML filtering using dynamic query
#             html_filter = HTMLContentFilter(user_query)
            
#             # Also search for specific HTML attributes containing query terms
#             query_words = user_query.lower().split()
#             query_pattern = '|'.join(re.escape(word) for word in query_words)
            
#             print(f"\n--- Searching HTML attributes for: '{user_query}' ---\n")
            
#             # Create dynamic regex patterns for different attributes
#             patterns = [
#                 rf'class="[^"]*(?:{query_pattern})[^"]*"',
#                 rf'alt="[^"]*(?:{query_pattern})[^"]*"', 
#                 rf'id="[^"]*(?:{query_pattern})[^"]*"',
#                 rf'data-[^=]*="[^"]*(?:{query_pattern})[^"]*"'
#             ]
            
#             for pattern in patterns:
#                 matches = re.findall(pattern, result.html, re.IGNORECASE)
#                 if matches:
#                     attr_type = pattern.split('=')[0].replace('rf\'', '').replace('[^"]*(?:', '')
#                     print(f"Found {attr_type} matches:")
#                     for match in matches[:5]:  # Show first 5 matches
#                         print(f"  - {match}")
            
#             filtered_html = html_filter.filter_content(result.html)
            
#             print(f"\n--- Custom HTML Filtered Content for '{user_query}' ---\n")
#             # print(filtered_html[:3000] + "..." if len(filtered_html) > 3000 else filtered_html)
            
#         else:
#             print("Error:", result.error_message)

# if __name__ == "__main__":
#     print("=== Standard BM25 Approach ===")
#     asyncio.run(main())
    
#     print("\n\n=== Alternative HTML Filtering Approach ===")
#     asyncio.run(alternative_approach())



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
    # Only follow URLs with specific patterns

    # Only include specific content types
    ContentTypeFilter(allowed_types=["text/html"])
    ])

    config = CrawlerRunConfig(
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=2, 
            filter_chain=filter_chain,
            include_external=False,
            max_pages=10,              # Maximum number of pages to crawl (optional)
            score_threshold=0.0  
        ),
        scraping_strategy=LXMLWebScrapingStrategy(),
        verbose=True
    )

    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun("https://github.com/", config=config)

        print(f"Crawled {len(results)} pages in total")

        # Access individual results
        for result in results[:3]:  # Show first 3 results
            print(f"URL: {result.url}")
            print(f"Depth: {result.metadata.get('depth', 0)}")
            print(f"results:{results}")

if __name__ == "__main__":
    asyncio.run(main())
