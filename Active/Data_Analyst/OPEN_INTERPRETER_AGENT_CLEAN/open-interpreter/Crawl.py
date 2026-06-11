import argparse
import asyncio
import os
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.extraction_strategy import LLMExtractionStrategy
from pydantic import BaseModel, Field

# Define a model for the extraction schema.
class OpenAIModelFee(BaseModel):
    model_name: str = Field(..., description="Name of the OpenAI model.")
    input_fee: str = Field(..., description="Fee for input token for the OpenAI model.")
    output_fee: str = Field(..., description="Fee for output token for the OpenAI model.")

async def main(url, provider, api_token, extraction_instruction):
    browser_config = BrowserConfig(verbose=True)
    run_config = CrawlerRunConfig(
        word_count_threshold=1,
        extraction_strategy=LLMExtractionStrategy(
            # Use the provided provider and API token.
            provider=provider,
            api_token=api_token,
            schema=OpenAIModelFee.schema(),
            extraction_type="schema",
            instruction=extraction_instruction
        ),
        cache_mode=CacheMode.BYPASS,
    )
    
    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(url=url, config=run_config)
        print(result.extracted_content)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run a crawl4ai scraping task with customizable parameters."
    )
    parser.add_argument(
        "--url",
        type=str,
        required=True,
        help="URL to scrape."
    )
    parser.add_argument(
        "--provider",
        type=str,
        default="openai/gpt-4o",
        help="Provider for extraction (default: openai/gpt-4o)."
    )
    parser.add_argument(
        "--api_token",
        type=str,
        default=os.getenv("OPENAI_API_KEY"),
        help="API token for the provider (default: environment variable OPENAI_API_KEY)."
    )
    parser.add_argument(
        "--instruction",
        type=str,
        default=(
            "From the crawled content, extract all mentioned model names along with their fees "
            "for input and output tokens. Do not miss any models in the entire content. One extracted "
            "model JSON format should look like this: "
            "{\"model_name\": \"GPT-4\", \"input_fee\": \"US$10.00 / 1M tokens\", \"output_fee\": \"US$30.00 / 1M tokens\"}."
        ),
        help="Extraction instruction for the scraping task."
    )

    args = parser.parse_args()
    asyncio.run(main(args.url, args.provider, args.api_token, args.instruction))
